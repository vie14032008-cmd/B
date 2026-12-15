using System.Text.Json;

namespace Qt06CloEngine.Domain;

/// <summary>
/// Loads authoritative built-in course presets from builtin_course_presets.json (SSoT).
/// </summary>
public sealed class CoursePresetCatalog
{
    private readonly Dictionary<string, CoursePreset> _presets;

    public CoursePresetCatalog()
    {
        var path = ResolvePresetsPath();
        var json = File.ReadAllText(path);
        var loaded = JsonSerializer.Deserialize<Dictionary<string, CoursePreset>>(json)
                     ?? throw new InvalidOperationException($"Failed to deserialize presets from {path}");
        _presets = new Dictionary<string, CoursePreset>(StringComparer.OrdinalIgnoreCase);
        foreach (var (key, preset) in loaded)
        {
            _presets[key.Trim().ToUpperInvariant()] = preset;
        }
    }

    public IReadOnlyList<string> CourseCodes => [.. _presets.Keys];

    public IReadOnlyList<CoursePreset> ListAll() => [.. _presets.Values];

    public CoursePreset? TryGet(string? courseCode)
    {
        if (string.IsNullOrWhiteSpace(courseCode))
        {
            return null;
        }
        var key = courseCode.Trim().ToUpperInvariant();
        return _presets.TryGetValue(key, out var preset) ? preset : null;
    }

    public CoursePreset Resolve(string courseCode, CoursePreset? overridePreset)
    {
        if (overridePreset is not null)
        {
            return overridePreset;
        }
        var found = TryGet(courseCode);
        if (found is null)
        {
            throw new KeyNotFoundException($"Unsupported course code: {courseCode}");
        }
        return found;
    }

    private static string ResolvePresetsPath()
    {
        var envPath = Environment.GetEnvironmentVariable("QT06_PRESETS_PATH");
        if (!string.IsNullOrWhiteSpace(envPath) && File.Exists(envPath))
        {
            return envPath;
        }

        var candidates = new[]
        {
            Path.Combine(AppContext.BaseDirectory, "builtin_course_presets.json"),
            Path.Combine(Directory.GetCurrentDirectory(), "builtin_course_presets.json"),
            Path.GetFullPath(Path.Combine(Directory.GetCurrentDirectory(), "..", "shared", "builtin_course_presets.json")),
            Path.GetFullPath(Path.Combine(Directory.GetCurrentDirectory(), "..", "..", "services", "shared", "builtin_course_presets.json")),
            Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", "..", "shared", "builtin_course_presets.json")),
        };

        foreach (var candidate in candidates)
        {
            if (File.Exists(candidate))
            {
                return candidate;
            }
        }

        throw new FileNotFoundException(
            "Could not locate builtin_course_presets.json. Set QT06_PRESETS_PATH or place it alongside the executable."
        );
    }
}
