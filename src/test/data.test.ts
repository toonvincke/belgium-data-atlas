import { describe, expect, it } from "vitest";

import { filterMunicipalities, getProvinces, getDatasets, getSource, getFillLayer, getLayerGroups, getLayers, getStandaloneLayers, getLayerRows, getMunicipalities, toggleLayer, getSeries, getValue, getIndicators, getMunicipality, getIndicatorYears, getFiscalIncome, getPopulation, getRvaUnemployment, getAgeStructure, isRealIndicator, getRailStationCount, getElectionResult, getElectionLists, getLeadingListCounts, getElectionResultByType, getElectionListColor, getElectionListsByType, getLeadingListCountsByType, getTransitStopCount, getTransitStopCounts, TRANSIT_SOURCE_METADATA, getPopulationDensity, VEHICLE_FLEET_YEARS, getADIRecord, getBuildingPermitAnnual, getRealEstateAnnual, POPULATION_YEARS, RVA_YEARS, pearson, YEARS, getInsights, getInsightStats } from "@/data";

describe("Belgium Insight data modules", () => {
  it("uses recognisable fixed colours for major Belgian political parties", () => {
    expect(getElectionListColor("n-va")).toBe("#FFD500");
    expect(getElectionListColor("vlaams-belang")).toBe("#171717");
    expect(getElectionListColor("cd-v")).toBe("#F28C28");
    expect(getElectionListColor("vooruit")).toBe("#E94B35");
    expect(getElectionListColor("ps")).toBe("#E30613");
    expect(getElectionListColor("mr")).toBe("#0756A5");
    expect(getElectionListColor("open-vld")).toBe("#1687C9");
    expect(getElectionListColor("groen")).toBe("#55A630");
    expect(getElectionListColor("ecolo")).toBe("#78BE20");
    expect(getElectionListColor("ptb")).toBe("#C8102E");
    expect(getElectionListColor("pvda")).toBe("#C8102E");
    expect(getElectionListColor("les-engages")).toBe("#00A6A6");
    expect(getElectionListColor("defi")).toBe("#D41480");
    expect(getElectionListColor("vooruit")).toBe(getElectionListColor("vooruit-brussels"));
    expect(getElectionListColor("ptb")).toBe(getElectionListColor("ptb-pvda"));
  });

  it("only exposes intelligence analyses calculated from validated official data", () => {
    const insights = getInsights();
    expect(insights).toHaveLength(1);
    expect(insights.map((item) => item.id)).not.toContain("rail-density");
    for (const insight of insights) {
      expect(insight.sourceLabel.length).toBeGreaterThan(0);
      expect(insight.referencePeriod.length).toBeGreaterThan(0);
      const stats = getInsightStats(insight);
      expect(stats.points.length).toBeGreaterThan(500);
      expect(stats.points.every((point) => Number.isFinite(point.x) && Number.isFinite(point.y))).toBe(true);
      expect(Number.isFinite(stats.r)).toBe(true);
    }
  });

  it("computes a Pearson correlation", () => {
    expect(pearson([1, 2, 3, 4], [2, 4, 6, 8]).r).toBeCloseTo(1);
    expect(pearson([1, 2, 3, 4], [8, 6, 4, 2]).r).toBeCloseTo(-1);
    expect(pearson([1, 2, 3], [5, 5, 5]).r).toBe(0);
  });

  it("uses the official reference periods for every indicator", () => {
    for (const m of getMunicipalities()) {
      for (const ind of getIndicators()) {
        const expectedYears = getIndicatorYears(ind.id);
        const actualYears = getSeries(m.id, ind.id).map((p) => p.year);
        if (ind.id === "density") {
          expect(expectedYears).toEqual(POPULATION_YEARS);
          expect(actualYears).toEqual(POPULATION_YEARS);
          expect(getPopulationDensity(m.id)?.densityByYear).toHaveLength(35);
        } else if (ind.id === "unemployment") {
          const rva = getRvaUnemployment(m.id);
          expect(expectedYears).toEqual(RVA_YEARS);
          expect(actualYears).toEqual(RVA_YEARS.filter((_, index) => rva?.jobSeekingFullUnemployedByYear[index] != null));
        } else if (ind.id === "carsPer1000") {
          expect(expectedYears).toEqual(VEHICLE_FLEET_YEARS);
          expect(actualYears).toEqual(VEHICLE_FLEET_YEARS);
        } else if (ind.id === "adiMedianIncome" || ind.id === "adiPovertyRisk") {
          expect(expectedYears).toEqual([2020, 2021, 2022, 2023, 2024]);
          expect(actualYears).toEqual(expectedYears.filter((year) => getADIRecord(m.id, year)?.qualityStatus !== undefined && getADIRecord(m.id, year)?.qualityStatus !== "suppressed"));
        } else if (ind.id === "nationalityAcquisitions") {
          expect(expectedYears).toEqual(Array.from({ length: 34 }, (_, index) => 1992 + index));
          expect(actualYears).toEqual(expectedYears);
        } else if (ind.id === "nonBelgianResidents" || ind.id === "nonBelgianShare") {
          expect(expectedYears).toEqual(Array.from({ length: 35 }, (_, index) => 1992 + index));
          expect(actualYears).toEqual(expectedYears);
        } else if (["belgianBackgroundResidents", "belgianBackgroundShare", "belgianForeignBackgroundResidents", "belgianForeignBackgroundShare", "bornAbroadResidents", "bornAbroadShare"].includes(ind.id)) {
          expect(expectedYears).toEqual(Array.from({ length: 27 }, (_, index) => 2000 + index));
          expect(actualYears).toEqual(expectedYears);
        } else if (["internalMigrationIn", "internalMigrationOut", "internalMigrationBalance", "internationalImmigration", "internationalEmigration", "internationalMigrationBalance"].includes(ind.id)) {
          expect(expectedYears).toEqual(Array.from({ length: 34 }, (_, index) => 1992 + index));
          expect(actualYears).toEqual(expectedYears);
        } else if (ind.id === "newDwellingsPermitted" || ind.id === "residentialRenovationPermits") {
          const metric = ind.id === "newDwellingsPermitted" ? "residentialNewDwellings" : "residentialRenovations";
          expect(actualYears).toEqual(expectedYears.filter((year) => typeof getBuildingPermitAnnual(m.id, year)?.[metric] === "number"));
        } else if (ind.id === "medianHousePrice" || ind.id === "medianApartmentPrice") {
          const propertyType = ind.id === "medianHousePrice" ? "allHouses" : "apartments";
          expect(actualYears).toEqual(expectedYears.filter((year) => typeof getRealEstateAnnual(m.id, propertyType, year)?.median === "number"));
        } else if (ind.id === "netCommutingBalance" || ind.id === "localWorkplaceShare") {
          expect(expectedYears).toEqual([2021]);
          expect(actualYears).toEqual([2021]);
        } else {
          expect(actualYears).toEqual(expectedYears);
        }
        if (ind.id === "income") expect(getFiscalIncome(m.id)).toBeDefined();
        else if (ind.id === "population" || ind.id === "density") {
          expect(expectedYears).toEqual(POPULATION_YEARS);
          expect(getPopulation(m.id)?.populationByYear).toHaveLength(35);
        } else if (ind.id === "unemployment") {
          expect(getRvaUnemployment(m.id)?.jobSeekingFullUnemployedByYear).toHaveLength(10);
        } else if (ind.id === "medianAge") expect(expectedYears).toEqual([2026]);
        else if (ind.id === "adiMedianIncome" || ind.id === "adiPovertyRisk") expect(expectedYears).toEqual([2020, 2021, 2022, 2023, 2024]);
        else if (ind.id === "nationalityAcquisitions") expect(expectedYears).toEqual(Array.from({ length: 34 }, (_, index) => 1992 + index));
        else if (ind.id === "nonBelgianResidents" || ind.id === "nonBelgianShare") expect(expectedYears).toEqual(Array.from({ length: 35 }, (_, index) => 1992 + index));
        else if (["belgianBackgroundResidents", "belgianBackgroundShare", "belgianForeignBackgroundResidents", "belgianForeignBackgroundShare", "bornAbroadResidents", "bornAbroadShare"].includes(ind.id)) expect(expectedYears).toEqual(Array.from({ length: 27 }, (_, index) => 2000 + index));
        else if (["internalMigrationIn", "internalMigrationOut", "internalMigrationBalance", "internationalImmigration", "internationalEmigration", "internationalMigrationBalance"].includes(ind.id)) expect(expectedYears).toEqual(Array.from({ length: 34 }, (_, index) => 1992 + index));
        else if (ind.id === "dwellingStock" || ind.id === "apartmentShare") expect(expectedYears).toEqual([2023, 2024, 2025, 2026]);
        else if (["ownerOccupiedShare", "renterShare", "unoccupiedDwellingsShare"].includes(ind.id)) expect(expectedYears).toEqual([2011, 2021]);
        else if (["newDwellingsPermitted", "residentialRenovationPermits"].includes(ind.id)) expect(expectedYears).toEqual(Array.from({ length: 30 }, (_, index) => 1996 + index));
        else if (ind.id === "medianHousePrice" || ind.id === "medianApartmentPrice") expect(expectedYears).toEqual(Array.from({ length: 16 }, (_, index) => 2010 + index));
        else if (ind.id === "activeVatEnterprises") expect(expectedYears).toEqual([2025]);
        else if (ind.id === "carsPer1000") expect(expectedYears).toEqual([...VEHICLE_FLEET_YEARS]);
        else if (ind.id === "householdsWithoutCarPct" || ind.id === "carsPerHousehold") expect(expectedYears).toEqual(Array.from({ length: 9 }, (_, index) => 2017 + index));
        else if (ind.id === "netCommutingBalance" || ind.id === "localWorkplaceShare") expect(expectedYears).toEqual([2021]);
        else if (ind.id === "leadingListShare") expect(expectedYears).toEqual([2024]);
        else expect(expectedYears).toEqual([...YEARS]);
      }
    }
  });

  it("uses the official Statbel population-density series for all 565 municipalities and 35 years", () => {
    const dataset = getDatasets().find((item) => item.id === "statbel-population-density");
    expect(dataset?.status).toBe("validated");
    expect(isRealIndicator("density")).toBe(true);
    for (const municipality of getMunicipalities()) {
      const density = getPopulationDensity(municipality.id);
      expect(density?.densityByYear).toHaveLength(35);
      expect(density?.areaKm2ByYear).toHaveLength(35);
      expect(density?.densityByYear.every((value) => Number.isFinite(value) && value > 0)).toBe(true);
      expect(getSeries(municipality.id, "density").map((point) => point.year)).toEqual(POPULATION_YEARS);
      expect(getValue(municipality.id, "density", 2026)).toBe(density?.densityByYear[34]);
    }
  });

  it("calculates median age from the validated Statbel 2026 age structure for all 565 municipalities", () => {
    expect(getDatasets().find((item) => item.id === "statbel-age-structure")?.status).toBe("validated");
    expect(getDatasets().find((item) => item.id === "statbel-population-density")?.status).toBe("validated");
    expect(isRealIndicator("medianAge")).toBe(true);
    for (const municipality of getMunicipalities()) {
      const age = getAgeStructure(municipality.id);
      expect(age).toBeDefined();
      expect(age?.population).toBe(getPopulation(municipality.id)?.populationByYear[34]);
      expect(age?.medianAge).toBe(getValue(municipality.id, "medianAge", 2026));
      expect(age?.maleByAge).toHaveLength(101);
      expect(age?.femaleByAge).toHaveLength(101);
      const maleTotal = age?.maleByAge.reduce((sum, n) => sum + n, 0) ?? 0;
      const femaleTotal = age?.femaleByAge.reduce((sum, n) => sum + n, 0) ?? 0;
      expect(maleTotal + femaleTotal).toBe(age?.population);
    }
  });

  it("has complete, validated Statbel and RVA datasets for all 565 municipalities", () => {
    const dataset = getDatasets().find((item) => item.id === "statbel-fiscal-income");
    expect(dataset?.status).toBe("validated");
    expect(getDatasets().find((item) => item.id === "statbel-population")?.status).toBe("validated");
    expect(getDatasets().find((item) => item.id === "rva-full-unemployment")?.status).toBe("validated");
    for (const municipality of getMunicipalities()) {
      expect(getFiscalIncome(municipality.id)?.wealthIndex).toBeGreaterThan(0);
      expect(getPopulation(municipality.id)?.populationByYear).toHaveLength(35);
      expect(getValue(municipality.id, "population")).toBe(getPopulation(municipality.id)?.populationByYear[34]);
      expect(getRvaUnemployment(municipality.id)?.jobSeekingFullUnemployedByYear).toHaveLength(10);
    }
  });

  it("has validated Infrabel and official 2019/2024 Chamber results for all current municipalities", () => {
    const datasets = getDatasets();
    for (const id of ["statbel-population", "statbel-age-structure", "statbel-fiscal-income", "statbel-adi-income-2024", "statbel-lfs-employment-20-64", "statbel-lfs-unemployment-activity-15-64", "statbel-vat-business-survival", "statbel-education-attainment", "statbel-neet-15-29", "statbel-lifelong-learning-12-months", "statbel-road-safety-100km", "federal-police-safety-monitor-2024", "statbel-average-gross-monthly-wage", "statbel-silc-poverty-inequality", "statbel-nationality-acquisitions", "statbel-nationality-population", "eurostat-education-attainment", "eurostat-early-leavers", "eurostat-lifelong-learning", "eurostat-student-enrolments", "eurostat-study-orientation", "eurostat-education-participation", "eurostat-tertiary-student-concentration", "rva-full-unemployment", "ngi-municipal-boundaries", "infrabel-lines", "infrabel-stations", "elections-chamber-2019-2024", "elections-european-2024", "elections-regional", "belgian-transit-stops"]) {
      expect(datasets.find((item) => item.id === id)?.status).toBe("validated");
    }
    const municipalities = getMunicipalities();
    expect(getLayerRows("income")).toHaveLength(565);
    expect(getLayerRows("density")).toHaveLength(565);
    expect(getLayerRows("rail")).toHaveLength(565);
    expect(getLayerRows("transitStops")).toHaveLength(565);
    expect(getLayerRows("elections")).toHaveLength(565);
    expect(getLayerRows("electionsEuropean")).toHaveLength(565);
    expect(getLayerRows("electionsRegional")).toHaveLength(565);
    expect(getLeadingListCounts(2024).length).toBeGreaterThan(0);
    expect(getLeadingListCountsByType("european").length).toBeGreaterThan(0);
    expect(getLeadingListCountsByType("regional").length).toBeGreaterThan(0);
    expect(getElectionLists(2019).length).toBeGreaterThan(0);
    for (const municipality of municipalities) {
      expect(getRailStationCount(municipality.id)).toBeGreaterThanOrEqual(0);
      const transitCounts = getTransitStopCounts(municipality.id);
      expect(getTransitStopCount(municipality.id)).toBe(transitCounts.total);
      expect(transitCounts.total).toBe(transitCounts.delijn + transitCounts.stibmivb + transitCounts.tec);
      for (const year of [2019, 2024] as const) {
        const result = getElectionResult(municipality.id, year);
        expect(result).toBeDefined();
        expect(result?.validVotes).toBeGreaterThan(0);
        expect(result?.shares[0]?.listId).toBe(result?.leadingListId);
        expect(result?.leadingListShare).toBe(result?.shares[0]?.share);
        expect(result?.shares.reduce((sum, item) => sum + item.votes, 0)).toBe(result?.validVotes);
        expect(result?.shares.reduce((sum, item) => sum + item.share, 0)).toBeCloseTo(100, 0);
      }
    }
  });

  it("retains per-operator transit source attribution and feed update dates", () => {
    expect(TRANSIT_SOURCE_METADATA.operators.map((operator) => operator.operator)).toEqual(["delijn", "stibmivb", "tec"]);
    for (const operator of TRANSIT_SOURCE_METADATA.operators) {
      expect(operator.feedUrl).toMatch(/^https:\/\//);
      expect(operator.feedUpdateDate).toMatch(/^20\d{2}-\d{2}-\d{2}$/);
    }
    expect(TRANSIT_SOURCE_METADATA.retrievedAt).toMatch(/^20\d{2}-\d{2}-\d{2}T/);
  });

  it("has validated De Lijn, MIVB/STIB and TEC stop counts for all current municipalities", () => {
    expect(getDatasets().find((item) => item.id === "belgian-transit-stops")?.status).toBe("validated");
    expect(getLayerRows("transitStops")).toHaveLength(565);
    const assignedStops = getMunicipalities().reduce(
      (sum, municipality) => sum + getTransitStopCount(municipality.id),
      0,
    );
    expect(assignedStops).toBeGreaterThan(50000);
    for (const municipality of getMunicipalities()) {
      const counts = getTransitStopCounts(municipality.id);
      expect(counts.total).toBe(counts.delijn + counts.stibmivb + counts.tec);
      expect(counts.total).toBeGreaterThanOrEqual(0);
    }
  });

  it("has validated 2024 European and regional results for all 565 current municipalities", () => {
    expect(getDatasets().find((item) => item.id === "elections-european-2024")?.status).toBe("validated");
    expect(getDatasets().find((item) => item.id === "elections-regional")?.status).toBe("validated");
    expect(getElectionListsByType("european").length).toBeGreaterThan(0);
    expect(getElectionListsByType("regional").length).toBeGreaterThan(0);
    let germanCommunityCount = 0;
    for (const municipality of getMunicipalities()) {
      for (const type of ["european", "regional"] as const) {
        const result = getElectionResultByType(municipality.id, type);
        expect(result).toBeDefined();
        expect(result?.year).toBe(2024);
        expect(result?.validVotes).toBeGreaterThan(0);
        expect(result?.shares[0]?.listId).toBe(result?.leadingListId);
        expect(result?.leadingListShare).toBe(result?.shares[0]?.share);
        expect(result?.shares.reduce((sum, item) => sum + item.votes, 0)).toBe(result?.validVotes);
        expect(result?.shares.reduce((sum, item) => sum + item.share, 0)).toBeCloseTo(100, 0);
      }
      if (getElectionResultByType(municipality.id, "germanCommunity")) germanCommunityCount += 1;
    }
    expect(germanCommunityCount).toBe(9);
  });

  it("lists every Belgian municipality once", () => {
    const all = getMunicipalities();
    expect(all).toHaveLength(565);
    expect(new Set(all.map((m) => m.id)).size).toBe(565);
    expect(getLayerRows("population")).toHaveLength(565);
    expect(getLayerRows("medianAge")).toHaveLength(565);
    expect(getLayerRows("density")).toHaveLength(565);
  });

  it("keeps only one colour layer on at a time", () => {
    const next = toggleLayer(["municipalities", "population", "rail"], "unemployment");
    expect(next).toEqual(["municipalities", "rail", "unemployment"]);
    expect(getFillLayer(next)).toBe("unemployment");
    expect(toggleLayer(next, "unemployment")).toEqual(["municipalities", "rail"]);
    expect(toggleLayer(["population"], "rail")).toEqual(["population", "rail"]);
  });

  it("lists every layer once: population on its own, the rest under a main theme", () => {
    const groups = getLayerGroups();
    expect(getStandaloneLayers().map((l) => l.id)).toEqual(["municipalities"]);
    expect(groups.find((g) => g.id === "demography")?.layers.map((l) => l.id)).toEqual(["population", "density", "medianAge"]);
    expect(groups.find((g) => g.id === "economy")?.layers.map((l) => l.id)).toEqual(["income", "adiPovertyRisk", "activeVatEnterprises"]);
    expect(groups.find((g) => g.id === "work")?.layers.map((l) => l.id)).toEqual(["unemployment", "netCommutingBalance", "localWorkplaceShare"]);
    expect(groups.find((g) => g.id === "housing")?.layers.map((l) => l.id)).toEqual(["dwellingStock", "apartmentShare"]);
    expect(groups.find((g) => g.id === "mobility")?.layers.map((l) => l.id)).toEqual(["carsPer1000", "householdsWithoutCarPct", "rail", "transitStops"]);
    expect(groups.find((g) => g.id === "politics")?.layers.map((l) => l.id)).toEqual(["elections", "electionsEuropean", "electionsRegional"]);
    const listed = [...getStandaloneLayers(), ...groups.flatMap((g) => g.layers)].map((l) => l.id).sort();
    expect(listed).toEqual(getLayers().map((l) => l.id).sort());
  });

  it("has unique dataset identifiers and exactly forty-six validated datasets", () => {
    const datasets = getDatasets();
    const ids = datasets.map((dataset) => dataset.id);
    expect(new Set(ids).size).toBe(ids.length);
    expect(datasets.filter((dataset) => dataset.status === "validated")).toHaveLength(46);
  });

  it("covers all nine sources in the catalogue", () => {
    expect(new Set(getDatasets().map((d) => d.source))).toEqual(new Set(["statbel", "rva", "infrabel", "ngi", "elections", "mobility", "eurostat", "federalPolice", "asylum"]));
  });

  it("provides an official HTTPS portal link for every source attribution", () => {
    const sourceIds = new Set(getDatasets().map((dataset) => dataset.source));
    expect(sourceIds.size).toBe(9);
    for (const sourceId of sourceIds) {
      const source = getSource(sourceId);
      expect(source.url).toMatch(/^https:\/\//);
      expect(new URL(source.url).hostname).not.toBe("");
    }
  });

  it("keeps every validated dataset catalogue record complete and linked to registered source metadata", () => {
    for (const dataset of getDatasets()) {
      expect(dataset.title.trim()).not.toBe("");
      expect(dataset.theme.trim()).not.toBe("");
      expect(dataset.description.trim()).not.toBe("");
      expect(dataset.granularity.trim()).not.toBe("");
      expect(dataset.expectedFormat.trim()).not.toBe("");
      expect(dataset.expectedCadence.trim()).not.toBe("");
      expect(dataset.feeds.length).toBeGreaterThan(0);
      expect(dataset.referencePeriod?.trim()).toBeTruthy();
      expect(dataset.license?.trim()).toBeTruthy();
      expect(new URL(dataset.sourceUrl).protocol).toBe("https:");
      expect(getSource(dataset.source).portal.trim()).not.toBe("");
    }
  });

  it("filters municipalities by region and by province", () => {
    expect(getProvinces("Vlaanderen")).toEqual(["Antwerpen", "Limburg", "Oost-Vlaanderen", "Vlaams-Brabant", "West-Vlaanderen"]);
    expect(getProvinces()).toHaveLength(11);
    const flanders = filterMunicipalities({ region: "Vlaanderen" });
    expect(flanders).toHaveLength(285);
    expect(flanders.every((m) => m.region === "Vlaanderen")).toBe(true);
    const liege = filterMunicipalities({ province: "Luik" });
    expect(liege).toHaveLength(84);
    expect(liege.every((m) => m.province === "Luik" && m.region === "Wallonië")).toBe(true);
    expect(filterMunicipalities({ region: "Vlaanderen", province: "Luik" })).toHaveLength(0);
    expect(filterMunicipalities({ province: "West-Vlaanderen", query: "brug" }).map((m) => m.name)).toContain("Brugge");
  });
});
