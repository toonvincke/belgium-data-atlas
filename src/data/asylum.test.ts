import { describe, expect, it } from "vitest";

import {
  ASYLUM_APPLICATIONS,
  ASYLUM_DECISIONS,
  ASYLUM_METADATA,
  getAsylumApplicationSeries,
  getAsylumLatest,
  getAsylumRecognitionSeries,
  getDatasets,
  getLayers,
  getSource,
} from "@/data";

describe("DVZ and CGVS national asylum statistics", () => {
  it("reconciles first and subsequent applications to the annual total of persons", () => {
    expect(ASYLUM_APPLICATIONS.map((point) => point.year)).toEqual(ASYLUM_METADATA.applicationReferenceYears);
    for (const point of ASYLUM_APPLICATIONS) {
      expect(point.firstApplications + point.subsequentApplications).toBe(point.totalPersons);
    }
    expect(getAsylumApplicationSeries().map((point) => point.year)).toEqual([2016,2017,2018,2019,2020,2021,2022,2023,2024,2025]);
  });

  it("reconciles all published CGVS decision outcome categories to persons affected", () => {
    expect(ASYLUM_DECISIONS.map((point) => point.year)).toEqual(ASYLUM_METADATA.decisionReferenceYears);
    for (const point of ASYLUM_DECISIONS) {
      expect(
        point.refugeeStatus
        + point.subsidiaryProtection
        + point.refusals
        + point.intermediaryDecisions
        + point.statusEndedOrRevoked,
      ).toBe(point.totalPersons);
    }
    expect(getAsylumRecognitionSeries().at(-1)?.value).toBe(8987);
  });

  it("matches the latest official 2025 totals and preserves person-count units", () => {
    const latest = getAsylumLatest();
    expect(latest.applications.totalPersons).toBe(34439);
    expect(latest.applications.firstApplications).toBe(27574);
    expect(latest.applications.subsequentApplications).toBe(6865);
    expect(latest.decisions.totalPersons).toBe(31457);
    expect(latest.decisions.refugeeStatus).toBe(8369);
    expect(latest.decisions.subsidiaryProtection).toBe(618);
    expect(ASYLUM_METADATA.applicationUnit).toBe("personen");
    expect(ASYLUM_METADATA.decisionUnit).toBe("personen");
    expect(ASYLUM_METADATA.geography).toBe("België");
  });

  it("registers the official source and catalogue entry without creating a map layer", () => {
    expect(getSource("asylum").name).toBe("DVZ / CGVS");
    expect(getDatasets().some((dataset) => dataset.id === "dofi-cgrs-asylum-national")).toBe(true);
    expect(getLayers().map((layer) => layer.id)).not.toContain("asylum");
  });
});
