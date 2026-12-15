using System.Text.Json.Serialization;

namespace Qt06CloEngine.Domain;

public sealed record AssessmentCriterion
{
    [JsonPropertyName("key")]
    public string Key { get; init; } = string.Empty;

    [JsonPropertyName("label")]
    public string Label { get; init; } = string.Empty;

    [JsonPropertyName("component")]
    public string Component { get; init; } = "QT";

    [JsonPropertyName("weight_hp")]
    public double WeightHp { get; init; }

    [JsonPropertyName("weight_in_component")]
    public double WeightInComponent { get; init; }

    [JsonPropertyName("max_raw")]
    public double MaxRaw { get; init; } = 10.0;

    [JsonPropertyName("scoring_mode")]
    public string ScoringMode { get; init; } = "weighted_10";

    [JsonPropertyName("clo_splits")]
    public Dictionary<string, double>? CloSplits { get; init; }

    [JsonPropertyName("clo_rational_splits")]
    public Dictionary<string, int[]>? CloRationalSplits { get; init; }
}

public sealed record CloDefinition
{
    [JsonPropertyName("code")]
    public string Code { get; init; } = string.Empty;

    [JsonPropertyName("weight")]
    public double Weight { get; init; }

    [JsonPropertyName("max_point")]
    public double MaxPoint { get; init; }

    [JsonPropertyName("description")]
    public string Description { get; init; } = string.Empty;

    [JsonPropertyName("plo")]
    public string Plo { get; init; } = string.Empty;

    [JsonPropertyName("pi")]
    public string Pi { get; init; } = string.Empty;
}

public sealed record PloMapping
{
    [JsonPropertyName("plo")]
    public string Plo { get; init; } = string.Empty;

    [JsonPropertyName("pi")]
    public string Pi { get; init; } = string.Empty;

    [JsonPropertyName("description")]
    public string Description { get; init; } = string.Empty;

    [JsonPropertyName("evidence")]
    public string Evidence { get; init; } = string.Empty;

    [JsonPropertyName("tool")]
    public string Tool { get; init; } = "Rubric";

    [JsonPropertyName("standard")]
    public string Standard { get; init; } = "Tối thiểu 70% người học đáp ứng";
}

public sealed record CoursePreset
{
    [JsonPropertyName("code")]
    public string Code { get; init; } = string.Empty;

    [JsonPropertyName("name")]
    public string Name { get; init; } = string.Empty;

    [JsonPropertyName("english_name")]
    public string EnglishName { get; init; } = string.Empty;

    [JsonPropertyName("credits")]
    public string Credits { get; init; } = "3";

    [JsonPropertyName("total_hours")]
    public string TotalHours { get; init; } = "45";

    [JsonPropertyName("version")]
    public string Version { get; init; } = "2026.1";

    [JsonPropertyName("qt_weight")]
    public double QtWeight { get; init; } = 0.5;

    [JsonPropertyName("ck_weight")]
    public double CkWeight { get; init; } = 0.5;

    [JsonPropertyName("has_ck")]
    public bool HasCk { get; init; } = true;

    [JsonPropertyName("rounding_mode")]
    public string RoundingMode { get; init; } = "mround_0.5";

    [JsonPropertyName("individual_threshold")]
    public double IndividualThreshold { get; init; } = 0.60;

    [JsonPropertyName("class_threshold")]
    public double ClassThreshold { get; init; } = 0.70;

    [JsonPropertyName("criteria")]
    public List<AssessmentCriterion> Criteria { get; init; } = [];

    [JsonPropertyName("clos")]
    public List<CloDefinition> Clos { get; init; } = [];

    [JsonPropertyName("plo_mappings")]
    public List<PloMapping>? PloMappings { get; init; }

    [JsonPropertyName("notes")]
    public List<string>? Notes { get; init; }
}

public sealed record ParsedStudentRecord
{
    [JsonPropertyName("row_no")]
    public int RowNo { get; init; }

    [JsonPropertyName("student_id")]
    public string StudentId { get; init; } = string.Empty;

    [JsonPropertyName("last_name")]
    public string LastName { get; init; } = string.Empty;

    [JsonPropertyName("first_name")]
    public string FirstName { get; init; } = string.Empty;

    [JsonPropertyName("class_name")]
    public string ClassName { get; init; } = string.Empty;

    [JsonPropertyName("raw_scores")]
    public Dictionary<string, double?>? RawScores { get; init; }

    [JsonPropertyName("source_cells")]
    public Dictionary<string, string>? SourceCells { get; init; }

    [JsonPropertyName("absent_fields")]
    public List<string>? AbsentFields { get; init; }

    [JsonPropertyName("is_absent")]
    public bool IsAbsent { get; init; }

    [JsonPropertyName("excel_qt")]
    public double? ExcelQt { get; init; }

    [JsonPropertyName("excel_ck")]
    public double? ExcelCk { get; init; }

    [JsonPropertyName("excel_total")]
    public double? ExcelTotal { get; init; }
}

public sealed record CalculatedStudentDto
{
    [JsonPropertyName("row_no")]
    public int RowNo { get; init; }

    [JsonPropertyName("student_id")]
    public string StudentId { get; init; } = string.Empty;

    [JsonPropertyName("last_name")]
    public string LastName { get; init; } = string.Empty;

    [JsonPropertyName("first_name")]
    public string FirstName { get; init; } = string.Empty;

    [JsonPropertyName("full_name")]
    public string FullName { get; init; } = string.Empty;

    [JsonPropertyName("class_name")]
    public string ClassName { get; init; } = string.Empty;

    [JsonPropertyName("raw_scores")]
    public Dictionary<string, double?> RawScores { get; init; } = new();

    [JsonPropertyName("source_cells")]
    public Dictionary<string, string> SourceCells { get; init; } = new();

    [JsonPropertyName("absent_fields")]
    public List<string> AbsentFields { get; init; } = [];

    [JsonPropertyName("is_absent")]
    public bool IsAbsent { get; init; }

    [JsonPropertyName("excel_qt")]
    public double? ExcelQt { get; init; }

    [JsonPropertyName("excel_ck")]
    public double? ExcelCk { get; init; }

    [JsonPropertyName("excel_total")]
    public double? ExcelTotal { get; init; }

    [JsonPropertyName("calc_qt_raw")]
    public double? CalcQtRaw { get; init; }

    [JsonPropertyName("calc_qt")]
    public double? CalcQt { get; init; }

    [JsonPropertyName("calc_ck_raw")]
    public double? CalcCkRaw { get; init; }

    [JsonPropertyName("calc_ck")]
    public double? CalcCk { get; init; }

    [JsonPropertyName("calc_total")]
    public double? CalcTotal { get; init; }

    [JsonPropertyName("calc_total_mround")]
    public double? CalcTotalMround { get; init; }

    [JsonPropertyName("letter_grade")]
    public string LetterGrade { get; init; } = "F";

    [JsonPropertyName("clo_scores")]
    public Dictionary<string, double> CloScores { get; init; } = new();

    [JsonPropertyName("clo_passed")]
    public Dictionary<string, bool> CloPassed { get; init; } = new();

    [JsonPropertyName("has_discrepancy")]
    public bool HasDiscrepancy { get; init; }

    [JsonPropertyName("discrepancy_fields")]
    public List<string> DiscrepancyFields { get; init; } = [];

    [JsonPropertyName("reconciled_values")]
    public Dictionary<string, double> ReconciledValues { get; init; } = new();
}

public sealed record CloSummaryItem
{
    [JsonPropertyName("clo_code")]
    public string CloCode { get; init; } = string.Empty;

    [JsonPropertyName("max_point")]
    public double MaxPoint { get; init; }

    [JsonPropertyName("threshold_point")]
    public double ThresholdPoint { get; init; }

    [JsonPropertyName("passed")]
    public int Passed { get; init; }

    [JsonPropertyName("sample_size")]
    public int SampleSize { get; init; }

    [JsonPropertyName("rate")]
    public double Rate { get; init; }

    [JsonPropertyName("rate_pct")]
    public double RatePct { get; init; }

    [JsonPropertyName("conclusion")]
    public string Conclusion { get; init; } = "Không đạt";
}

public sealed record BatchSummaryDto
{
    [JsonPropertyName("total_students")]
    public int TotalStudents { get; init; }

    [JsonPropertyName("absent_count")]
    public int AbsentCount { get; init; }

    [JsonPropertyName("discrepancy_count")]
    public int DiscrepancyCount { get; init; }

    [JsonPropertyName("clos")]
    public Dictionary<string, CloSummaryItem> Clos { get; init; } = new();

    [JsonPropertyName("grade_distribution")]
    public Dictionary<string, int> GradeDistribution { get; init; } = new();

    [JsonPropertyName("average_score")]
    public double AverageScore { get; init; }
}

public sealed record CalculateRequest
{
    [JsonPropertyName("course_code")]
    public string CourseCode { get; init; } = string.Empty;

    [JsonPropertyName("students")]
    public List<ParsedStudentRecord> Students { get; init; } = [];

    [JsonPropertyName("course_preset")]
    public CoursePreset? CoursePreset { get; init; }
}

public sealed record CalculateResponse
{
    [JsonPropertyName("course_code")]
    public string CourseCode { get; init; } = string.Empty;

    [JsonPropertyName("students")]
    public List<CalculatedStudentDto> Students { get; init; } = [];

    [JsonPropertyName("summary")]
    public BatchSummaryDto Summary { get; init; } = new();
}
