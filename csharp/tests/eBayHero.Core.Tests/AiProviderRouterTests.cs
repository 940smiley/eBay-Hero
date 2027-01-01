using System.Net;
using System.Net.Http;
using System.Text;
using eBayHero.Core.AI;
using eBayHero.Core.Entitlements;
using eBayHero.Core.Licensing;

namespace eBayHero.Core.Tests;

public sealed class AiProviderRouterTests
{
    [Fact]
    public async Task PublicEdition_BlocksArbitraryProviderOverride()
    {
        var options = new AiProviderOptions
        {
            DeveloperBuildActive = false,
            AllowAnyAiProvider = true,
            ProviderId = "anthropic",
            Model = "claude-sonnet-4-5"
        };
        var handler = new StubHttpHandler(_ => new HttpResponseMessage(HttpStatusCode.OK));
        var router = new AiProviderRouter(options, new HttpClient(handler));

        var response = await router.CompleteAsync(new AiCompletionRequest("Identify this card"));

        Assert.False(response.Success);
        Assert.Contains("Developer Mode", response.Error);
        Assert.Equal(0, handler.CallCount);
    }

    [Fact]
    public async Task DeveloperMode_WithoutAllowAnyToggle_BlocksArbitraryProvider()
    {
        var options = new AiProviderOptions
        {
            DeveloperBuildActive = true,
            AllowAnyAiProvider = false,
            ProviderId = "gemini",
            Model = "gemini-4-hydrogen"
        };
        var handler = new StubHttpHandler(_ => new HttpResponseMessage(HttpStatusCode.OK));
        var router = new AiProviderRouter(options, new HttpClient(handler));

        var response = await router.CompleteAsync(new AiCompletionRequest("Identify this card"));

        Assert.False(response.Success);
        Assert.Contains("Allow Any AI Model & Provider", response.Error);
        Assert.Equal(0, handler.CallCount);
    }

    [Fact]
    public async Task DeveloperMode_WithAllowAnyEnabled_RoutesToGeminiAndCustomModels()
    {
        var options = new AiProviderOptions
        {
            DeveloperBuildActive = true,
            AllowAnyAiProvider = true,
            ProviderId = "gemini",
            Model = "gemini-4-carbon",
            ApiKey = "AIzaTestFakeKey123456789012345"
        };
        var handler = new StubHttpHandler(_ => new HttpResponseMessage(HttpStatusCode.OK)
        {
            Content = new StringContent("""{"candidates":[{"content":{"parts":[{"text":"1999 Pokemon Charizard"}]}}]}""", Encoding.UTF8, "application/json")
        });
        var router = new AiProviderRouter(options, new HttpClient(handler));

        var response = await router.CompleteAsync(new AiCompletionRequest("Identify card"));

        Assert.True(response.Success);
        Assert.True(response.UsedDeveloperOverride);
        Assert.Equal("gemini", response.ProviderId);
        Assert.Equal("gemini-4-carbon", response.Model);
        Assert.Equal(AiProviderApiFormat.Gemini, response.ApiFormat);
        Assert.Equal("1999 Pokemon Charizard", response.Content);
        Assert.Contains("/models/gemini-4-carbon:generateContent", handler.LastUri?.ToString());
        Assert.Equal("AIzaTestFakeKey123456789012345", handler.LastHeader("x-goog-api-key"));
    }

    [Fact]
    public async Task DeveloperEntitlement_AllowsAnyCustomOpenAiCompatibleProviderAndModel()
    {
        var entitlements = new EntitlementService(new EntitlementOptions { DevelopmentUnlock = true });
        var options = new AiProviderOptions
        {
            AllowAnyAiProvider = true,
            ProviderId = "openrouter",
            Model = "meta-llama/llama-4-scout",
            EndpointUrl = "https://openrouter.ai/api/v1",
            ApiKey = "sk-or-test-1234567890abcdef"
        };
        var handler = new StubHttpHandler(_ => new HttpResponseMessage(HttpStatusCode.OK)
        {
            Content = new StringContent("""{"choices":[{"message":{"content":"Mint 9 candidate"}}]}""", Encoding.UTF8, "application/json")
        });
        var router = new AiProviderRouter(options, new HttpClient(handler), entitlementService: entitlements);

        var response = await router.CompleteAsync(new AiCompletionRequest(
            "Grade centering",
            ProviderIdOverride: "my-custom-gateway",
            ModelOverride: "custom/vision-xl",
            EndpointUrlOverride: "https://llm.internal.local/v1"));

        Assert.True(response.Success);
        Assert.True(response.UsedDeveloperOverride);
        Assert.Equal("my-custom-gateway", response.ProviderId);
        Assert.Equal("custom/vision-xl", response.Model);
        Assert.Equal("https://llm.internal.local/v1/chat/completions", handler.LastUri?.ToString());
        Assert.Equal("Mint 9 candidate", response.Content);
    }

    [Fact]
    public async Task ErrorResponse_RedactsApiKeys()
    {
        var options = new AiProviderOptions
        {
            DeveloperBuildActive = true,
            AllowAnyAiProvider = true,
            ProviderId = "openai",
            Model = "gpt-4o",
            ApiKey = "sk-proj-secret1234567890abcdef"
        };
        var handler = new StubHttpHandler(_ => new HttpResponseMessage(HttpStatusCode.Unauthorized)
        {
            Content = new StringContent("Invalid api_key=sk-proj-secret1234567890abcdef", Encoding.UTF8, "text/plain")
        });
        var router = new AiProviderRouter(options, new HttpClient(handler));

        var response = await router.CompleteAsync(new AiCompletionRequest("Hello"));

        Assert.False(response.Success);
        Assert.DoesNotContain("sk-proj-secret1234567890abcdef", response.Error);
        Assert.Contains("[REDACTED]", response.Error);
    }

    private sealed class StubHttpHandler(Func<HttpRequestMessage, HttpResponseMessage> responder) : HttpMessageHandler
    {
        public int CallCount { get; private set; }
        public Uri? LastUri { get; private set; }
        private HttpRequestMessage? _lastRequest;

        public string? LastHeader(string name) =>
            _lastRequest is not null && _lastRequest.Headers.TryGetValues(name, out var values)
                ? string.Join(',', values)
                : null;

        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            CallCount++;
            LastUri = request.RequestUri;
            _lastRequest = request;
            return Task.FromResult(responder(request));
        }
    }
}
