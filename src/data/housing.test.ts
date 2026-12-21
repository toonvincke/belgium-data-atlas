import { describe, expect, it } from "vitest";
import { getMunicipalities } from "./municipalities";
import {
  getBuildingPermitAnnual,
  getBuildingPermitYtd,
  getBuildingStockSummary,
  getHousingCensusSummary,
  getHousingComparisonGeographies,
  getHousingGeoCodes,
  getLatestRealEstate,
  getRealEstateAnnual,
  getRealEstateLatestPeriod,
} from "./housing";

describe("Statbel housing datasets", () => {
  it("covers every current municipality in the 2026 building stock and 2021 housing Census", () => {
    const municipalities = getMunicipalities();
    expect(municipalities).toHaveLength(565);
    expect(new Set(municipalities.map((municipality) => municipality.id)).size).toBe(565);

    for (const municipality of municipalities) {
      expect(getBuildingStockSummary(municipality.id, 2026), municipality.name).toBeDefined();
      expect(getHousingCensusSummary(municipality.id, 2021), municipality.name).toBeDefined();
      expect(getHousingGeoCodes(municipality.id).municipality).toBe(municipality.id);
    }
  });

  it("provides the 2023–2026 cadastral dwelling stock", () => {
    const belgium = getBuildingStockSummary("01000", 2026);
    expect(belgium?.dwellings).toBeGreaterThan(0);
    expect(belgium?.buildings).toBeGreaterThan(0);
    expect(belgium?.apartmentShare).toBeGreaterThanOrEqual(0);
    expect(belgium?.apartmentShare).toBeLessThanOrEqual(100);
  });

  it("provides Census ownership and occupancy indicators", () => {
    const belgium = getHousingCensusSummary("01000", 2021);
    const belgium2011 = getHousingCensusSummary("01000", 2011);
    expect(belgium?.ownerShare).toBeGreaterThan(0);
    expect(belgium?.ownerShare).toBeLessThan(100);
    expect(belgium?.renterShare).toBeGreaterThan(0);
    expect(belgium?.ownerShare! + belgium?.renterShare!).toBeCloseTo(100, 5);
    expect(belgium2011?.ownerShare! + belgium2011?.renterShare!).toBeLessThan(100);
    expect(belgium?.unoccupiedShare).toBeGreaterThanOrEqual(0);
    expect(belgium?.unoccupiedShare).toBeLessThan(100);
  });

  it("provides annual and year-to-date building permit data", () => {
    const annual = getBuildingPermitAnnual("01000", 2025);
    const ytd = getBuildingPermitYtd("01000");
    expect(annual?.residentialNewDwellings).toBeGreaterThan(0);
    expect(ytd?.throughMonth).toBeGreaterThan(0);
    expect(ytd?.metrics.residentialNewDwellings).toBeGreaterThan(0);
  });

  it("provides direct annual and latest-quarter real-estate aggregates", () => {
    const annual2025 = getRealEstateAnnual("01000", "allHouses", 2025);
    const latest = getLatestRealEstate("01000", "allHouses");
    const latestApartments = getLatestRealEstate("01000", "apartments");
    const period = getRealEstateLatestPeriod();
    expect(annual2025?.transactions).toBeGreaterThan(0);
    expect(annual2025?.median).toBeGreaterThan(0);
    expect(latest?.transactions).toBeGreaterThan(0);
    expect(latest?.year).toBe(period.year);
    expect(period.period).toMatch(/^Q[1-4]$/);
    expect(latestApartments?.transactions).toBeGreaterThan(0);
  });

  it("preserves suppressed real-estate medians for low-volume municipalities", () => {
    const lowVolume = getRealEstateAnnual("84016", "allHouses", 2013);
    expect(lowVolume?.transactions).toBe(14);
    expect(lowVolume?.median).toBeNull();
    expect(getLatestRealEstate("germanSpeaking", "allHouses")).toBeUndefined();
  });

  it("maps Brussels and the German-speaking Community to the correct comparison geographies", () => {
    const brussels = getHousingGeoCodes("21001");
    expect(brussels.region).toBe("04000");
    expect(brussels.province).toBeUndefined();

    const germanSpeaking = getHousingGeoCodes("63001");
    expect(germanSpeaking.community).toBe("germanSpeaking");
    expect(getHousingComparisonGeographies("63001").some((geo) => geo.level === "community")).toBe(true);
    expect(getBuildingStockSummary("germanSpeaking", 2026)?.dwellings).toBeGreaterThan(0);
  });
});
