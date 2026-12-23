import { mkdir, writeFile } from "node:fs/promises";
import { getIndicators, getIndicatorYears, isRealIndicator } from "../src/data/indicators";

const indicators = getIndicators();
const seen = new Set<string>();
const report = indicators.map((indicator) => {
  const years = getIndicatorYears(indicator.id);
  const flags: string[] = [];
  if (seen.has(indicator.id)) flags.push("duplicate_indicator_id");
  seen.add(indicator.id);
  if (!indicator.label?.trim()) flags.push("missing_label");
  if (!indicator.shortLabel?.trim()) flags.push("missing_short_label");
  if (!indicator.unit?.trim()) flags.push("missing_unit");
  if (!indicator.description?.trim()) flags.push("missing_definition_or_limitation");
  if (!indicator.proposedSource?.trim()) flags.push("missing_source");
  if (!years.length) flags.push("no_reference_years");
  if (years.some((year, index) => !Number.isInteger(year) || (index > 0 && year <= years[index - 1]))) {
    flags.push("invalid_or_unsorted_reference_years");
  }
  if (!isRealIndicator(indicator.id)) flags.push("not_marked_as_real_indicator");
  const explicitDenominator = /(van de totale bevolking|gedeeld door de totale bevolking|de noemer is het totaal|van alle huishoudens|van alle werkenden met werkplaats in de gemeente|van alle kadastrale woongelegenheden|in de totale conventionele woningvoorraad)/i.test(indicator.description);
  if (indicator.unit.includes("%") && !explicitDenominator) {
    flags.push("percentage_denominator_needs_manual_review");
  }
  if (years.length === 1) flags.push("single_reference_year_or_snapshot");
  if (indicator.id === "unemployment" && years[years.length - 1] === 2026 && !/(2026.*oktober|oktober.*2026|t\.e\.m\. oktober)/i.test(indicator.description)) {
    flags.push("partial_period_label_missing");
  }
  return {
    id: indicator.id,
    label: indicator.label,
    shortLabel: indicator.shortLabel,
    unit: indicator.unit,
    description: indicator.description,
    source: indicator.proposedSource,
    years,
    flags,
  };
});

const issues = report.filter((item) => item.flags.some((flag) =>
  !["single_reference_year_or_snapshot"].includes(flag)
));
const output = {
  checkedAt: new Date().toISOString(),
  indicatorCount: report.length,
  uniqueIndicatorIds: seen.size,
  indicators: report,
  manualReviewItems: issues,
};
await mkdir("audit-artifacts", { recursive: true });
await writeFile("audit-artifacts/indicator-metadata-audit.json", JSON.stringify(output, null, 2) + "\n");
console.log(JSON.stringify({
  indicatorCount: output.indicatorCount,
  uniqueIndicatorIds: output.uniqueIndicatorIds,
  manualReviewCount: issues.length,
  flaggedIndicators: issues.map((item) => ({ id: item.id, flags: item.flags })),
}, null, 2));
