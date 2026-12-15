namespace Qt06CloEngine.Domain;

/// <summary>
/// Pure 128-bit decimal QT06 domain policy and grading rules mirroring services/shared/qt06_rules.py.
/// </summary>
public static class Qt06DomainRules
{
    public const decimal IndividualPassRatio = 0.60m;
    public const decimal ClassPassRatio = 0.70m;
    public const decimal DiscrepancyTolerance = 0.001m;
    public const decimal HalfStep = 0.5m;

    public static readonly IReadOnlyList<string> GradeOrder =
    [
        "F", "F+", "D", "D+", "C", "C+", "B", "B+", "A"
    ];

    private static readonly (decimal UpperBound, string Grade)[] GradeUpperBounds =
    [
        (3.0m, "F"),
        (4.0m, "F+"),
        (4.8m, "D"),
        (5.5m, "D+"),
        (6.3m, "C"),
        (7.0m, "C+"),
        (7.8m, "B"),
        (8.5m, "B+")
    ];

    /// <summary>
    /// Round non-negative decimal to nearest multiple of step using AwayFromZero (matches Excel MROUND / Python ROUND_HALF_UP).
    /// </summary>
    public static decimal MroundHalfStep(decimal value, decimal step = HalfStep)
    {
        return Math.Round(value / step, 0, MidpointRounding.AwayFromZero) * step;
    }

    public static decimal RoundOneDecimal(decimal value)
    {
        return Math.Round(value, 1, MidpointRounding.AwayFromZero);
    }

    public static decimal QuantizeFourDecimals(decimal value)
    {
        return Math.Round(value, 4, MidpointRounding.AwayFromZero);
    }

    public static string ScoreToLetterGrade(decimal? score, bool isAbsent = false)
    {
        if (isAbsent || score is null)
        {
            return "F";
        }
        var s = score.Value;
        foreach (var (upper, grade) in GradeUpperBounds)
        {
            if (s < upper)
            {
                return grade;
            }
        }
        return "A";
    }

    public static bool IsDiscrepant(double? excelValue, decimal? calcValue, decimal tolerance = DiscrepancyTolerance)
    {
        if (excelValue is null || calcValue is null)
        {
            return false;
        }
        var excelDec = (decimal)excelValue.Value;
        return Math.Abs(excelDec - calcValue.Value) > tolerance;
    }

    public static string EvaluateCloConclusion(int passedCount, int totalStudents, decimal classThreshold = ClassPassRatio)
    {
        if (totalStudents <= 0)
        {
            return "Không đạt";
        }
        var rate = (decimal)passedCount / totalStudents;
        return rate >= classThreshold ? "Đạt" : "Không đạt";
    }
}
