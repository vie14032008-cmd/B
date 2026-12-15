using System.Diagnostics;
using Qt06CloEngine.Application;
using Qt06CloEngine.Domain;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<CoursePresetCatalog>();
builder.Services.AddSingleton<CloCalculationService>();

var app = builder.Build();

app.Use(async (context, next) =>
{
    var sw = Stopwatch.StartNew();
    context.Response.OnStarting(() =>
    {
        sw.Stop();
        context.Response.Headers["X-Engine-Runtime"] = "dotnet-9";
        context.Response.Headers["X-Process-Time-Ms"] = sw.Elapsed.TotalMilliseconds.ToString("F2", System.Globalization.CultureInfo.InvariantCulture);
        return Task.CompletedTask;
    });
    await next();
});

app.MapGet("/health", (CoursePresetCatalog catalog) => Results.Ok(new
{
    status = "ok",
    service = "clo-engine-service",
    runtime = "dotnet-9",
    courses = catalog.CourseCodes,
}));

app.MapGet("/courses", (CoursePresetCatalog catalog) => Results.Ok(catalog.ListAll()));

app.MapGet("/courses/{courseCode}", (string courseCode, CoursePresetCatalog catalog) =>
{
    var preset = catalog.TryGet(courseCode);
    return preset is null
        ? Results.NotFound(new { detail = $"Unsupported course code: {courseCode}" })
        : Results.Ok(preset);
});

app.MapPost("/calculate", (CalculateRequest req, CoursePresetCatalog catalog, CloCalculationService engine) =>
{
    CoursePreset preset;
    try
    {
        preset = catalog.Resolve(req.CourseCode, req.CoursePreset);
    }
    catch (KeyNotFoundException ex)
    {
        return Results.NotFound(new { detail = ex.Message });
    }

    var response = engine.CalculateBatch(preset, req.Students);
    return Results.Ok(response);
});

app.Run();
