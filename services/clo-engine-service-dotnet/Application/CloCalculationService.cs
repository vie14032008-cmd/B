using Qt06CloEngine.Domain;

namespace Qt06CloEngine.Application;

/// <summary>
/// Stateless 128-bit decimal CLO Calculation Engine matching Python services/clo-engine-service/engine.py 100%.
/// </summary>
public sealed class CloCalculationService
{
    public CalculateResponse CalculateBatch(CoursePreset preset, IReadOnlyList<ParsedStudentRecord> records)
    {
        var calculated = new List<CalculatedStudentDto>(records.Count);
        foreach (var record in records)
        {
            calculated.Add(CalculateStudent(preset, record));
        }

        var summary = SummarizeClassAttainment(preset, calculated);
        return new CalculateResponse
        {
            CourseCode = preset.Code.ToUpperInvariant(),
            Students = calculated,
            Summary = summary,
        };
    }

    public CalculatedStudentDto CalculateStudent(CoursePreset preset, ParsedStudentRecord record)
    {
        var rawScores = record.RawScores ?? new Dictionary<string, double?>();
        var (qtRaw, calcQt, ckRaw, calcCk, calcTotal, calcTotalMround) = ComputeComponentScores(preset, rawScores);

        var cloTotals = ComputeCloTotals(preset, rawScores);
        var cloScores = new Dictionary<string, double>(cloTotals.Count + 4);
        foreach (var (code, val) in cloTotals)
        {
            cloScores[code] = (double)Qt06DomainRules.QuantizeFourDecimals(val);
        }
        AppendBm06DualSubscores(preset.Code, rawScores, calcCk, cloScores);

        var indThresh = (decimal)preset.IndividualThreshold;
        var cloPassed = new Dictionary<string, bool>(preset.Clos.Count);
        foreach (var clo in preset.Clos)
        {
            var threshPt = Qt06DomainRules.QuantizeFourDecimals((decimal)clo.MaxPoint * indThresh);
            cloPassed[clo.Code] = Qt06DomainRules.QuantizeFourDecimals(cloTotals[clo.Code]) >= threshPt;
        }

        var discrepancyFields = DetectDiscrepancies(preset, record, calcQt, calcCk, calcTotal);
        var letterGrade = Qt06DomainRules.ScoreToLetterGrade(calcTotal, record.IsAbsent);
        var fullName = $"{record.LastName} {record.FirstName}".Trim();

        return new CalculatedStudentDto
        {
            RowNo = record.RowNo,
            StudentId = record.StudentId,
            LastName = record.LastName,
            FirstName = record.FirstName,
            FullName = fullName,
            ClassName = record.ClassName,
            RawScores = new Dictionary<string, double?>(rawScores),
            SourceCells = record.SourceCells ?? new Dictionary<string, string>(),
            AbsentFields = record.AbsentFields ?? [],
            IsAbsent = record.IsAbsent,
            ExcelQt = record.ExcelQt,
            ExcelCk = record.ExcelCk,
            ExcelTotal = record.ExcelTotal,
            CalcQtRaw = (double)Qt06DomainRules.QuantizeFourDecimals(qtRaw),
            CalcQt = (double)calcQt,
            CalcCkRaw = ckRaw.HasValue ? (double)Qt06DomainRules.QuantizeFourDecimals(ckRaw.Value) : null,
            CalcCk = calcCk.HasValue ? (double)calcCk.Value : null,
            CalcTotal = (double)calcTotal,
            CalcTotalMround = (double)calcTotalMround,
            LetterGrade = letterGrade,
            CloScores = cloScores,
            CloPassed = cloPassed,
            HasDiscrepancy = discrepancyFields.Count > 0,
            DiscrepancyFields = discrepancyFields,
            ReconciledValues = new Dictionary<string, double>(),
        };
    }

    private static (decimal QtRaw, decimal CalcQt, decimal? CkRaw, decimal? CalcCk, decimal CalcTotal, decimal CalcTotalMround)
        ComputeComponentScores(CoursePreset preset, Dictionary<string, double?> rawScores)
    {
        var qtCriteria = preset.Criteria.Where(c => string.Equals(c.Component, "QT", StringComparison.OrdinalIgnoreCase)).ToList();
        var ckCriteria = preset.Criteria.Where(c => string.Equals(c.Component, "CK", StringComparison.OrdinalIgnoreCase)).ToList();

        var qtRaw = ComputeComponentRaw(qtCriteria, rawScores);
        var calcQt = Qt06DomainRules.MroundHalfStep(qtRaw);

        if (preset.HasCk && ckCriteria.Count > 0)
        {
            var ckRaw = ComputeComponentRaw(ckCriteria, rawScores);
            var calcCk = Qt06DomainRules.MroundHalfStep(ckRaw);
            var avg = calcQt * (decimal)preset.QtWeight + calcCk * (decimal)preset.CkWeight;
            var calcTotal = Qt06DomainRules.RoundOneDecimal(avg);
            var calcTotalMround = Qt06DomainRules.MroundHalfStep(avg);
            return (qtRaw, calcQt, ckRaw, calcCk, calcTotal, calcTotalMround);
        }

        return (qtRaw, calcQt, null, null, Qt06DomainRules.RoundOneDecimal(calcQt), calcQt);
    }

    private static decimal ComputeComponentRaw(List<AssessmentCriterion> criteria, Dictionary<string, double?> rawScores)
    {
        if (criteria.Count == 0)
        {
            return 0m;
        }

        var isAdditive = criteria.Any(c => string.Equals(c.ScoringMode, "additive", StringComparison.OrdinalIgnoreCase));
        decimal total = 0m;
        foreach (var c in criteria)
        {
            if (!rawScores.TryGetValue(c.Key, out var valOpt) || valOpt is null)
            {
                continue;
            }
            var valDec = (decimal)valOpt.Value;
            total += isAdditive ? valDec : (decimal)c.WeightInComponent * valDec;
        }
        return total;
    }

    private static Dictionary<string, decimal> ComputeCloTotals(CoursePreset preset, Dictionary<string, double?> rawScores)
    {
        var cloTotals = new Dictionary<string, decimal>(preset.Clos.Count);
        foreach (var clo in preset.Clos)
        {
            cloTotals[clo.Code] = 0m;
        }

        foreach (var c in preset.Criteria)
        {
            var valDec = rawScores.TryGetValue(c.Key, out var valOpt) && valOpt.HasValue
                ? (decimal)valOpt.Value
                : 0m;

            if (c.CloRationalSplits is { Count: > 0 })
            {
                foreach (var (cloCode, pair) in c.CloRationalSplits)
                {
                    if (cloTotals.ContainsKey(cloCode) && pair.Length >= 2 && pair[1] != 0)
                    {
                        cloTotals[cloCode] += (valDec * pair[0]) / pair[1];
                    }
                }
            }
            else if (c.CloSplits is not null)
            {
                foreach (var (cloCode, weight) in c.CloSplits)
                {
                    if (cloTotals.ContainsKey(cloCode))
                    {
                        cloTotals[cloCode] += valDec * (decimal)weight;
                    }
                }
            }
        }
        return cloTotals;
    }

    private static void AppendBm06DualSubscores(
        string presetCode,
        Dictionary<string, double?> rawScores,
        decimal? calcCk,
        Dictionary<string, double> cloScores)
    {
        if (presetCode is not ("CMP6086" or "CMP1048"))
        {
            return;
        }

        decimal GetScore(string key) =>
            rawScores.TryGetValue(key, out var v) && v.HasValue ? (decimal)v.Value : 0m;

        var tc1 = GetScore("PRE_TC1");
        var tc2 = GetScore("PRE_TC2");
        var tc3 = GetScore("PRE_TC3");
        var tc4 = GetScore("PRE_TC4");
        cloScores["PRE_TOTAL"] = calcCk.HasValue ? (double)calcCk.Value : 0.0;

        if (presetCode == "CMP6086")
        {
            cloScores["PRE_CLO2"] = (double)Qt06DomainRules.QuantizeFourDecimals(0.30m * tc1 + 0.30m * tc2);
            cloScores["PRE_CLO3"] = (double)Qt06DomainRules.QuantizeFourDecimals(0.20m * tc3 + 0.20m * tc4);
        }
        else
        {
            cloScores["PRE_CLO2"] = (double)Qt06DomainRules.QuantizeFourDecimals(0.40m * tc1 + 0.20m * tc3);
            cloScores["PRE_CLO3"] = (double)Qt06DomainRules.QuantizeFourDecimals(0.10m * tc2 + 0.20m * tc4);
            cloScores["PRE_CLO4"] = (double)Qt06DomainRules.QuantizeFourDecimals(0.10m * tc1);
        }
    }

    private static List<string> DetectDiscrepancies(
        CoursePreset preset,
        ParsedStudentRecord record,
        decimal calcQt,
        decimal? calcCk,
        decimal calcTotal)
    {
        var fields = new List<string>(3);
        if (Qt06DomainRules.IsDiscrepant(record.ExcelQt, calcQt))
        {
            fields.Add("QT");
        }
        if (preset.HasCk && Qt06DomainRules.IsDiscrepant(record.ExcelCk, calcCk))
        {
            fields.Add("CK");
        }
        if (Qt06DomainRules.IsDiscrepant(record.ExcelTotal, calcTotal))
        {
            fields.Add("HP");
        }
        return fields;
    }

    private static BatchSummaryDto SummarizeClassAttainment(
        CoursePreset preset,
        IReadOnlyList<CalculatedStudentDto> students)
    {
        var totalStudents = students.Count;
        var gradeDist = new Dictionary<string, int>(Qt06DomainRules.GradeOrder.Count);
        foreach (var grade in Qt06DomainRules.GradeOrder)
        {
            gradeDist[grade] = 0;
        }

        var absentCount = 0;
        var discrepancyCount = 0;
        double scoreSum = 0.0;

        foreach (var st in students)
        {
            gradeDist[st.LetterGrade] = gradeDist.GetValueOrDefault(st.LetterGrade, 0) + 1;
            if (st.IsAbsent)
            {
                absentCount++;
            }
            if (st.HasDiscrepancy)
            {
                discrepancyCount++;
            }
            scoreSum += st.CalcTotal ?? 0.0;
        }

        var clsThresh = (decimal)preset.ClassThreshold;
        var closSummary = new Dictionary<string, CloSummaryItem>(preset.Clos.Count);
        foreach (var clo in preset.Clos)
        {
            var passedCount = students.Count(st => st.CloPassed.TryGetValue(clo.Code, out var ok) && ok);
            var rate = totalStudents > 0 ? (decimal)passedCount / totalStudents : 0m;
            var ratePct = Math.Round(rate * 100m, 1, MidpointRounding.AwayFromZero);

            closSummary[clo.Code] = new CloSummaryItem
            {
                CloCode = clo.Code,
                MaxPoint = clo.MaxPoint,
                ThresholdPoint = Math.Round(clo.MaxPoint * preset.IndividualThreshold, 2, MidpointRounding.ToEven),
                Passed = passedCount,
                SampleSize = totalStudents,
                Rate = (double)Qt06DomainRules.QuantizeFourDecimals(rate),
                RatePct = (double)ratePct,
                Conclusion = Qt06DomainRules.EvaluateCloConclusion(passedCount, totalStudents, clsThresh),
            };
        }

        var avgScore = totalStudents > 0
            ? Math.Round(scoreSum / totalStudents, 2, MidpointRounding.ToEven)
            : 0.0;

        return new BatchSummaryDto
        {
            TotalStudents = totalStudents,
            AbsentCount = absentCount,
            DiscrepancyCount = discrepancyCount,
            Clos = closSummary,
            GradeDistribution = gradeDist,
            AverageScore = avgScore,
        };
    }
}
