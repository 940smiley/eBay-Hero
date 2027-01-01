using eBayHero.Core.Entitlements;
using eBayHero.Core.Licensing;

namespace eBayHero.Core.AI;

/// <summary>Wire protocol used when dispatching an AI request.</summary>
public enum AiProviderApiFormat
{
    Auto = 0,
    LocalHeuristic = 1,
    OpenAiCompatible = 2,
    Gemini = 3,
    Anthropic = 4,
    Ollama = 5,
    Custom = 6
}

/// <summary>
/// Configuration for AI model/provider routing. Arbitrary third-party providers and
/// custom models require <see cref="AllowAnyAiProvider"/> alongside an active developer
/// edition or development entitlement.
/// </summary>
public sealed class AiProviderOptions
{
    public const string LocalHeuristicProviderId = "local-heuristic";
    public const string OpenAiProviderId = "openai";
    public const string LocalEndpointProviderId = "local-endpoint";

    /// <summary>Standard providers permitted in Public mode without developer override.</summary>
    public static IReadOnlySet<string> StandardProviderIds { get; } =
        new HashSet<string>(StringComparer.OrdinalIgnoreCase)
        {
            LocalHeuristicProviderId,
            OpenAiProviderId,
            LocalEndpointProviderId
        };

    public string ProviderId { get; set; } = LocalHeuristicProviderId;

    public string Model { get; set; } = string.Empty;

    public string EndpointUrl { get; set; } = string.Empty;

    public AiProviderApiFormat ApiFormat { get; set; } = AiProviderApiFormat.Auto;

    public string ApiKey { get; set; } = string.Empty;

    /// <summary>
    /// Developer-only override allowing any AI provider identifier, wire format, custom
    /// endpoint URL, and arbitrary model identifier.
    /// </summary>
    public bool AllowAnyAiProvider { get; set; }

    public bool DeveloperBuildActive { get; set; }

    public IReadOnlyDictionary<string, string>? CustomHeaders { get; set; }

    public double? Temperature { get; set; }

    public int? MaxTokens { get; set; }
}

public sealed record AiCompletionRequest(
    string Prompt,
    string? SystemInstruction = null,
    string? ProviderIdOverride = null,
    string? ModelOverride = null,
    string? EndpointUrlOverride = null,
    AiProviderApiFormat? ApiFormatOverride = null,
    string? ApiKeyOverride = null,
    double? Temperature = null,
    int? MaxTokens = null);

public sealed record AiCompletionResponse(
    bool Success,
    string ProviderId,
    string Model,
    AiProviderApiFormat ApiFormat,
    string Content,
    string? Error = null,
    bool UsedDeveloperOverride = false);

public sealed record AiProviderAccessDecision(
    bool Allowed,
    string EffectiveProviderId,
    string EffectiveModel,
    AiProviderApiFormat EffectiveFormat,
    bool UsedDeveloperOverride,
    string Reason);

public static class AiProviderPolicy
{
    public static bool IsDeveloperModeAuthorized(
        AiProviderOptions options,
        IProductAccessService? accessService = null,
        IEntitlementService? entitlementService = null)
    {
        if (options.DeveloperBuildActive)
        {
            return true;
        }

        if (accessService?.Current.Edition == ProductEdition.Development)
        {
            return true;
        }

        if (entitlementService is not null &&
            string.Equals(entitlementService.Snapshot.Source, "development", StringComparison.OrdinalIgnoreCase))
        {
            return true;
        }

        return false;
    }

    public static AiProviderAccessDecision Evaluate(
        AiProviderOptions options,
        AiCompletionRequest request,
        IProductAccessService? accessService = null,
        IEntitlementService? entitlementService = null)
    {
        ArgumentNullException.ThrowIfNull(options);
        ArgumentNullException.ThrowIfNull(request);

        var providerId = string.IsNullOrWhiteSpace(request.ProviderIdOverride)
            ? (string.IsNullOrWhiteSpace(options.ProviderId) ? AiProviderOptions.LocalHeuristicProviderId : options.ProviderId.Trim())
            : request.ProviderIdOverride.Trim();

        var hasOverride =
            !string.IsNullOrWhiteSpace(request.ProviderIdOverride) ||
            !string.IsNullOrWhiteSpace(request.ModelOverride) ||
            !string.IsNullOrWhiteSpace(request.EndpointUrlOverride) ||
            request.ApiFormatOverride.HasValue ||
            !AiProviderOptions.StandardProviderIds.Contains(providerId);

        var developerAuthorized = IsDeveloperModeAuthorized(options, accessService, entitlementService);
        var developerOverrideActive = developerAuthorized && options.AllowAnyAiProvider;

        if (!AiProviderOptions.StandardProviderIds.Contains(providerId) && !developerOverrideActive)
        {
            return new AiProviderAccessDecision(
                Allowed: false,
                EffectiveProviderId: providerId,
                EffectiveModel: request.ModelOverride ?? options.Model,
                EffectiveFormat: ResolveFormat(providerId, request.ApiFormatOverride ?? options.ApiFormat),
                UsedDeveloperOverride: false,
                Reason: $"AI provider '{providerId}' requires Developer Mode with 'Allow Any AI Model & Provider' enabled.");
        }

        if (hasOverride &&
            !AiProviderOptions.StandardProviderIds.Contains(providerId) &&
            !developerAuthorized)
        {
            return new AiProviderAccessDecision(
                Allowed: false,
                EffectiveProviderId: providerId,
                EffectiveModel: request.ModelOverride ?? options.Model,
                EffectiveFormat: ResolveFormat(providerId, request.ApiFormatOverride ?? options.ApiFormat),
                UsedDeveloperOverride: false,
                Reason: "Arbitrary AI provider and model overrides are restricted to Developer Mode.");
        }

        var format = ResolveFormat(providerId, request.ApiFormatOverride ?? options.ApiFormat);
        var model = !string.IsNullOrWhiteSpace(request.ModelOverride)
            ? request.ModelOverride.Trim()
            : (!string.IsNullOrWhiteSpace(options.Model) ? options.Model.Trim() : DefaultModelFor(providerId, format));

        return new AiProviderAccessDecision(
            Allowed: true,
            EffectiveProviderId: providerId,
            EffectiveModel: model,
            EffectiveFormat: format,
            UsedDeveloperOverride: developerOverrideActive && !string.Equals(providerId, AiProviderOptions.LocalHeuristicProviderId, StringComparison.OrdinalIgnoreCase),
            Reason: "Allowed.");
    }

    public static AiProviderApiFormat ResolveFormat(string providerId, AiProviderApiFormat configuredFormat)
    {
        if (configuredFormat != AiProviderApiFormat.Auto)
        {
            return configuredFormat;
        }

        return providerId.Trim().ToLowerInvariant() switch
        {
            AiProviderOptions.LocalHeuristicProviderId or "local" or "heuristic" => AiProviderApiFormat.LocalHeuristic,
            "gemini" or "google" or "google-gemini" => AiProviderApiFormat.Gemini,
            "anthropic" or "claude" => AiProviderApiFormat.Anthropic,
            "ollama" => AiProviderApiFormat.Ollama,
            "custom" => AiProviderApiFormat.Custom,
            _ => AiProviderApiFormat.OpenAiCompatible
        };
    }

    public static string DefaultModelFor(string providerId, AiProviderApiFormat format)
    {
        return format switch
        {
            AiProviderApiFormat.LocalHeuristic => "local-heuristic",
            AiProviderApiFormat.Gemini => "gemini-4-hydrogen",
            AiProviderApiFormat.Anthropic => "claude-sonnet-4-5",
            AiProviderApiFormat.Ollama => "qwen2.5-vl:7b",
            _ => string.Equals(providerId, AiProviderOptions.LocalEndpointProviderId, StringComparison.OrdinalIgnoreCase)
                ? "local-model"
                : "gpt-4o-mini"
        };
    }

    public static string DefaultEndpointFor(string providerId, AiProviderApiFormat format)
    {
        var normalized = providerId.Trim().ToLowerInvariant();
        if (normalized == "openrouter")
        {
            return "https://openrouter.ai/api/v1";
        }

        return format switch
        {
            AiProviderApiFormat.Gemini => "https://generativelanguage.googleapis.com/v1beta",
            AiProviderApiFormat.Anthropic => "https://api.anthropic.com/v1",
            AiProviderApiFormat.Ollama => "http://127.0.0.1:11434",
            AiProviderApiFormat.OpenAiCompatible => "https://api.openai.com/v1",
            _ => string.Empty
        };
    }
}

public interface IAiCompletionClient
{
    Task<AiCompletionResponse> CompleteAsync(AiCompletionRequest request, CancellationToken cancellationToken = default);
}
