import { describe, expect, it } from "vitest";

import {
  FEDASIL_RECEPTION_ANNUAL,
  FEDASIL_RECEPTION_LATEST,
  FEDASIL_RECEPTION_METADATA,
  getFedasilCapacitySeries,
  getFedasilOccupancySeries,
} from "@/data";

describe("Fedasil national reception capacity and occupancy", () => {
  it("covers the official annual 1 January series from 2022 through 2026", () => {
    expect(FEDASIL_RECEPTION_ANNUAL.map((row) => row.year)).toEqual([2022, 2023, 2024, 2025, 2026]);
    expect(FEDASIL_RECEPTION_ANNUAL.map((row) => row.capacity)).toEqual([29446, 33484, 35643, 36205, 34764]);
    expect(FEDASIL_RECEPTION_ANNUAL.map((row) => row.occupancyRate)).toEqual([94, 95, 95, 94, 93]);
    expect(getFedasilCapacitySeries()).toHaveLength(5);
    expect(getFedasilOccupancySeries()).toHaveLength(5);
    expect(FEDASIL_RECEPTION_METADATA.annualReferenceDate).toBe("1 januari");
  });

  it("keeps the latest 1 December 2026 snapshot separate from the annual 1 January series", () => {
    expect(FEDASIL_RECEPTION_LATEST).toMatchObject({
      referenceDate: "2026-12-01",
      capacity: 32692,
      occupiedPersons: 30089,
      occupancyRate: 92,
      collectiveCentres: 101,
    });
    expect(FEDASIL_RECEPTION_LATEST.occupiedPersons / FEDASIL_RECEPTION_LATEST.capacity * 100)
      .toBeCloseTo(92, 0);
    expect(FEDASIL_RECEPTION_METADATA.currentSnapshotDate).toBe("1 december 2026");
    expect(FEDASIL_RECEPTION_METADATA.geography).toBe("België");
  });
});
