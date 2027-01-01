using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
using eBayHero.Core.Entitlements;
using eBayHero.Core.Licensing;
using eBayHero.Core.Services;

namespace eBayHero.Core.AI;

/// <summary>
/// Multi-provider AI completion router supporting standard configured providers and, when
/// authorized in Developer Mode, any arbitrary AI provider, wire format, endpoint, and model.
/// </summary>
public sealed class AiProviderRouter : IAiCompletionClient
{
    private static readonly HttpClient SharedHttpClient = new() { Timeout = TimeSpan.FromSeconds(60) };

    private readonly AiProviderOptions _options;
    private readonly HttpClient _httpClient;
    private readonly IProductAccessService? _accessService;
    private readonly IEntitlementService? _entitlementService;
    private readonly ISecretRedactor _redactor;

    public AiProviderRouter(
        AiProviderOptions options,
        HttpClient? httpClient = null,
        IProductAccessService? accessService = null,
        IEntitlementService? entitlementService = null,
        ISecretRedactor? redactor = null)
    {
        _options = options ?? throw new ArgumentNullException(nameof(options));
        _httpClient = httpClient ?? SharedHttpClient;
        _accessService = accessService;
        _entitlementService = entitlementService;
        _redactor = redactor ?? new SecretRedactor();
    }

    public async Task<AiCompletionResponse> CompleteAsync(
        AiCompletionRequest request,
        CancellationToken cancellationToken = default)
    {
        var decision = AiProviderPolicy.Evaluate(_options, request, _accessService, _entitlementService);
        if (!decision.Allowed)
        {
            return new AiCompletionResponse(
                Success: false,
                ProviderId: decision.EffectiveProviderId,
                Model: decision.EffectiveModel,
                ApiFormat: decision.EffectiveFormat,
                Content: string.Empty,
                Error: decision.Reason,
                UsedDeveloperOverride: false);
        }

        if (decision.EffectiveFormat == AiProviderApiFormat.LocalHeuristic)
        {
            return new AiCompletionResponse(
                Success: true,
                ProviderId: decision.EffectiveProviderId,
                Model: decision.EffectiveModel,
                ApiFormat: decision.EffectiveFormat,
                Content: $"[local-heuristic] Processed prompt ({request.Prompt.Length} chars).",
                UsedDeveloperOverride: decision.UsedDeveloperOverride);
        }

        var endpoint = !string.IsNullOrWhiteSpace(request.EndpointUrlOverride)
            ? request.EndpointUrlOverride.Trim()
            : (!string.IsNullOrWhiteSpace(_options.EndpointUrl)
                ? _options.EndpointUrl.Trim()
                : AiProviderPolicy.DefaultEndpointFor(decision.EffectiveProviderId, decision.EffectiveFormat));

        if (!Uri.TryCreate(endpoint, UriKind.Absolute, out var baseUri) ||
            (baseUri.Scheme != Uri.UriSchemeHttp && baseUri.Scheme != Uri.UriSchemeHttps))
        {
            return new AiCompletionResponse(
                Success: false,
                ProviderId: decision.EffectiveProviderId,
                Model: decision.EffectiveModel,
                ApiFormat: decision.EffectiveFormat,
                Content: string.Empty,
                Error: $"Invalid AI endpoint URL for provider '{decision.EffectiveProviderId}'.",
                UsedDeveloperOverride: decision.UsedDeveloperOverride);
        }

        var apiKey = !string.IsNullOrWhiteSpace(request.ApiKeyOverride)
            ? request.ApiKeyOverride
            : _options.ApiKey;

        try
        {
            using var httpRequest = BuildHttpRequest(decision, request, endpoint.TrimEnd('/'), apiKey);
            using var response = await _httpClient.SendAsync(httpRequest, cancellationToken).ConfigureAwait(false);
            var rawBody = await response.Content.ReadAsStringAsync(cancellationToken).ConfigureAwait(false);

            if (!response.IsSuccessStatusCode)
            {
                return new AiCompletionResponse(
                    Success: false,
                    ProviderId: decision.EffectiveProviderId,
                    Model: decision.EffectiveModel,
                    ApiFormat: decision.EffectiveFormat,
                    Content: string.Empty,
                    Error: _redactor.Redact($"Provider '{decision.EffectiveProviderId}' returned HTTP {(int)response.StatusCode}: {Truncate(rawBody, 400)}"),
                    UsedDeveloperOverride: decision.UsedDeveloperOverride);
            }

            var content = ExtractResponseText(decision.EffectiveFormat, rawBody);
            return new AiCompletionResponse(
                Success: true,
                ProviderId: decision.EffectiveProviderId,
                Model: decision.EffectiveModel,
                ApiFormat: decision.EffectiveFormat,
                Content: content,
                UsedDeveloperOverride: decision.UsedDeveloperOverride);
        }
        catch (Exception ex) when (ex is not OperationCanceledException)
        {
            return new AiCompletionResponse(
                Success: false,
                ProviderId: decision.EffectiveProviderId,
                Model: decision.EffectiveModel,
                ApiFormat: decision.EffectiveFormat,
                Content: string.Empty,
                Error: _redactor.Redact(ex.Message),
                UsedDeveloperOverride: decision.UsedDeveloperOverride);
        }
    }

    private HttpRequestMessage BuildHttpRequest(
        AiProviderAccessDecision decision,
        AiCompletionRequest request,
        string baseUrl,
        string apiKey)
    {
        var temperature = request.Temperature ?? _options.Temperature;
        var maxTokens = request.MaxTokens ?? _options.MaxTokens;

        HttpRequestMessage msg;
        switch (decision.EffectiveFormat)
        {
            case AiProviderApiFormat.Gemini:
            {
                var url = baseUrl.Contains(":generateContent", StringComparison.OrdinalIgnoreCase)
                    ? baseUrl
                    : $"{baseUrl}/models/{Uri.EscapeDataString(decision.EffectiveModel)}:generateContent";

                var payload = new Dictionary<string, object?>
                {
                    ["contents"] = new[]
                    {
                        new
                        {
                            role = "user",
                            parts = new[] { new { text = request.Prompt } }
                        }
                    }
                };
                if (!string.IsNullOrWhiteSpace(request.SystemInstruction))
                {
                    payload["systemInstruction"] = new
                    {
                        parts = new[] { new { text = request.SystemInstruction } }
                    };
                }

                msg = new HttpRequestMessage(HttpMethod.Post, url)
                {
                    Content = new StringContent(JsonSerializer.Serialize(payload), Encoding.UTF8, "application/json")
                };
                if (!string.IsNullOrWhiteSpace(apiKey))
                {
                    msg.Headers.TryAddWithoutValidation("x-goog-api-key", apiKey);
                }
                break;
            }

            case AiProviderApiFormat.Anthropic:
            {
                var url = baseUrl.EndsWith("/messages", StringComparison.OrdinalIgnoreCase)
                    ? baseUrl
                    : $"{baseUrl}/messages";

                var payload = new Dictionary<string, object?>
                {
                    ["model"] = decision.EffectiveModel,
                    ["max_tokens"] = maxTokens ?? 1024,
                    ["messages"] = new[]
                    {
                        new { role = "user", content = request.Prompt }
                    }
                };
                if (!string.IsNullOrWhiteSpace(request.SystemInstruction))
                {
                    payload["system"] = request.SystemInstruction;
                }
                if (temperature.HasValue)
                {
                    payload["temperature"] = temperature.Value;
                }

                msg = new HttpRequestMessage(HttpMethod.Post, url)
                {
                    Content = new StringContent(JsonSerializer.Serialize(payload), Encoding.UTF8, "application/json")
                };
                msg.Headers.TryAddWithoutValidation("anthropic-version", "2023-06-01");
                if (!string.IsNullOrWhiteSpace(apiKey))
                {
                    msg.Headers.TryAddWithoutValidation("x-api-key", apiKey);
                }
                break;
            }

            case AiProviderApiFormat.Ollama:
            {
                var url = baseUrl.EndsWith("/api/chat", StringComparison.OrdinalIgnoreCase)
                    ? baseUrl
                    : $"{baseUrl}/api/chat";

                var messages = new List<object>();
                if (!string.IsNullOrWhiteSpace(request.SystemInstruction))
                {
                    messages.Add(new { role = "system", content = request.SystemInstruction });
                }
                messages.Add(new { role = "user", content = request.Prompt });

                var payload = new
                {
                    model = decision.EffectiveModel,
                    stream = false,
                    messages
                };
                msg = new HttpRequestMessage(HttpMethod.Post, url)
                {
                    Content = new StringContent(JsonSerializer.Serialize(payload), Encoding.UTF8, "application/json")
                };
                if (!string.IsNullOrWhiteSpace(apiKey))
                {
                    msg.Headers.Authorization = new AuthenticationHeaderValue("Bearer", apiKey);
                }
                break;
            }

            default:
            {
                var url = baseUrl.EndsWith("/chat/completions", StringComparison.OrdinalIgnoreCase)
                    ? baseUrl
                    : (baseUrl.EndsWith("/v1", StringComparison.OrdinalIgnoreCase)
                        ? $"{baseUrl}/chat/completions"
                        : $"{baseUrl}/v1/chat/completions");

                var messages = new List<object>();
                if (!string.IsNullOrWhiteSpace(request.SystemInstruction))
                {
                    messages.Add(new { role = "system", content = request.SystemInstruction });
                }
                messages.Add(new { role = "user", content = request.Prompt });

                var payload = new Dictionary<string, object?>
                {
                    ["model"] = decision.EffectiveModel,
                    ["messages"] = messages
                };
                if (temperature.HasValue)
                {
                    payload["temperature"] = temperature.Value;
                }
                if (maxTokens.HasValue)
                {
                    payload["max_tokens"] = maxTokens.Value;
                }

                msg = new HttpRequestMessage(HttpMethod.Post, url)
                {
                    Content = new StringContent(JsonSerializer.Serialize(payload), Encoding.UTF8, "application/json")
                };
                if (!string.IsNullOrWhiteSpace(apiKey))
                {
                    msg.Headers.Authorization = new AuthenticationHeaderValue("Bearer", apiKey);
                }
                break;
            }
        }

        if (_options.CustomHeaders is not null)
        {
            foreach (var (headerName, headerValue) in _options.CustomHeaders)
            {
                if (!string.IsNullOrWhiteSpace(headerName))
                {
                    msg.Headers.TryAddWithoutValidation(headerName, headerValue);
                }
            }
        }

        return msg;
    }

    internal static string ExtractResponseText(AiProviderApiFormat format, string rawJson)
    {
        if (string.IsNullOrWhiteSpace(rawJson))
        {
            return string.Empty;
        }

        try
        {
            using var doc = JsonDocument.Parse(rawJson);
            var root = doc.RootElement;

            switch (format)
            {
                case AiProviderApiFormat.Gemini:
                    if (root.TryGetProperty("candidates", out var candidates) &&
                        candidates.ValueKind == JsonValueKind.Array &&
                        candidates.GetArrayLength() > 0)
                    {
                        var first = candidates[0];
                        if (first.TryGetProperty("content", out var content) &&
                            content.TryGetProperty("parts", out var parts) &&
                            parts.ValueKind == JsonValueKind.Array)
                        {
                            var sb = new StringBuilder();
                            foreach (var part in parts.EnumerateArray())
                            {
                                if (part.TryGetProperty("text", out var textEl) && textEl.ValueKind == JsonValueKind.String)
                                {
                                    sb.Append(textEl.GetString());
                                }
                            }
                            return sb.ToString();
                        }
                    }
                    break;

                case AiProviderApiFormat.Anthropic:
                    if (root.TryGetProperty("content", out var contentArray) &&
                        contentArray.ValueKind == JsonValueKind.Array)
                    {
                        var sb = new StringBuilder();
                        foreach (var block in contentArray.EnumerateArray())
                        {
                            if (block.TryGetProperty("text", out var textEl) && textEl.ValueKind == JsonValueKind.String)
                            {
                                sb.Append(textEl.GetString());
                            }
                        }
                        return sb.ToString();
                    }
                    break;

                case AiProviderApiFormat.Ollama:
                    if (root.TryGetProperty("message", out var msgEl) &&
                        msgEl.TryGetProperty("content", out var ollamaContent) &&
                        ollamaContent.ValueKind == JsonValueKind.String)
                    {
                        return ollamaContent.GetString() ?? string.Empty;
                    }
                    if (root.TryGetProperty("response", out var respEl) && respEl.ValueKind == JsonValueKind.String)
                    {
                        return respEl.GetString() ?? string.Empty;
                    }
                    break;

                default:
                    if (root.TryGetProperty("choices", out var choices) &&
                        choices.ValueKind == JsonValueKind.Array &&
                        choices.GetArrayLength() > 0)
                    {
                        var firstChoice = choices[0];
                        if (firstChoice.TryGetProperty("message", out var choiceMsg) &&
                            choiceMsg.TryGetProperty("content", out var choiceContent) &&
                            choiceContent.ValueKind == JsonValueKind.String)
                        {
                            return choiceContent.GetString() ?? string.Empty;
                        }
                    }
                    break;
            }
        }
        catch (JsonException)
        {
            return rawJson;
        }

        return rawJson;
    }

    private static string Truncate(string value, int maxLength) =>
        value.Length <= maxLength ? value : value[..maxLength] + "...";
}
