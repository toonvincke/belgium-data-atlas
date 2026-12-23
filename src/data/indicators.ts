// Fiscal-income indicators are distinct from Statbel's equivalent disposable-income (ADI) measures.
import { getMunicipalities } from "./municipalities";
import { getElectionResult } from "./elections";
import { getADISeries } from "./adi";
import { getActiveVatEnterpriseCount } from "./active-vat-enterprises";
import { getPassengerCarsPer1000Series, VEHICLE_FLEET_YEARS } from "./vehicle-fleet";
import { getHouseholdCarOwnershipSeries, HOUSEHOLD_CAR_OWNERSHIP_YEARS } from "./household-car-ownership";
import { getCommutingSeries } from "./commuting";
import {
  getMunicipalNationalityAcquisitions,
  getNationalityAcquisitionSeries,
  NATIONALITY_ACQUISITION_YEARS,
} from "./nationality-acquisitions";
import {
  getMunicipalNationalityPopulation,
  getNationalityPopulationSeries,
  NATIONALITY_POPULATION_YEARS,
} from "./nationality-population";
import {
  getMunicipalPopulationOrigin,
  getPopulationOriginSeries,
  POPULATION_ORIGIN_YEARS,
} from "./population-origin";
import {
  getMunicipalPopulationMovement,
  getPopulationMovementSeries,
  POPULATION_MOVEMENT_YEARS,
} from "./population-movement";
import fiscalIncome from "./generated/statbel-fiscal-income-2024.json";
import populationData from "./generated/statbel-population-1992-2026.json";
import populationDensityData from "./generated/statbel-population-density-1992-2026.json";
import ageStructureData from "./generated/statbel-age-structure-2026.json";
import rvaData from "./generated/rva-unemployment-2017-2026.json";
import {
  BUILDING_PERMIT_ANNUAL_YEARS,
  HOUSING_CENSUS_YEARS,
  HOUSING_STOCK_YEARS,
  REAL_ESTATE_ANNUAL_YEARS,
  getBuildingPermitAnnual,
  getBuildingStockSummary,
  getHousingCensusSummary,
  getRealEstateAnnual,
} from "./housing";
import type { Indicator, IndicatorId, Metric, MetricId, Municipality, SeriesPoint } from "./types";

export const YEARS = [2019, 2020, 2021, 2022, 2023, 2024] as const;
export const POPULATION_YEARS = Array.from({ length: 35 }, (_, index) => 1992 + index);
export const RVA_YEARS = Array.from({ length: 10 }, (_, index) => 2017 + index);
export const FIRST_YEAR = 2019;
export const LATEST_YEAR = 2024;

type FiscalIncomeRecord = (typeof fiscalIncome.municipalities)[number];
type PopulationRecord = (typeof populationData.municipalities)[number];
type PopulationDensityRecord = (typeof populationDensityData.municipalities)[number];
type AgeStructureRecord = (typeof ageStructureData.municipalities)[number];
type RvaRecord = (typeof rvaData.municipalities)[number];
const INCOME_BY_MUNICIPALITY = new Map(fiscalIncome.municipalities.map((row) => [row.id, row] as const));
const POPULATION_BY_MUNICIPALITY = new Map(populationData.municipalities.map((row) => [row.id, row] as const));
const POPULATION_DENSITY_BY_MUNICIPALITY = new Map(populationDensityData.municipalities.map((row) => [row.id, row] as const));
const AGE_BY_MUNICIPALITY = new Map(ageStructureData.municipalities.map((row) => [row.id, row] as const));
const RVA_BY_MUNICIPALITY = new Map(rvaData.municipalities.map((row) => [row.id, row] as const));

const INDICATORS: Indicator[] = [
  {
    id: "population",
    label: "Bevolking",
    shortLabel: "Bevolking",
    unit: "inwoners",
    decimals: 0,
    description: "Inwoners ingeschreven in de gemeente op 1 januari.",
    proposedSource: "statbel",
  },
  {
    id: "density",
    label: "Bevolkingsdichtheid",
    shortLabel: "Dichtheid",
    unit: "inwoners/km²",
    decimals: 1,
    description: "Officiële Statbel-bevolkingsdichtheid per gemeente op 1 januari, 1992–2026. De historische oppervlakte per jaar is meegenomen.",
    proposedSource: "statbel",
  },
  {
    id: "unemployment",
    label: "RVA-werkzoekende werklozen",
    shortLabel: "RVA-werklozen",
    unit: "personen (jaargem.)",
    decimals: 1,
    description: "Gemiddeld aantal uitkeringsgerechtigde volledig werklozen die als werkzoekend geregistreerd staan (UVW-WZ). Dit is geen ILO-werkloosheidsgraad en omvat niet alle werkzoekenden. RVA, jaargemiddelden 2017–2026; 2026 t/m oktober.",
    proposedSource: "rva",
  },
  {
    id: "income",
    label: "Welvaartsindex",
    shortLabel: "Welvaartsindex",
    unit: "index",
    decimals: 1,
    description: "Welvaartsindex op basis van het gemiddeld netto belastbaar inkomen per inwoner; België = 100. Inkomstenjaar 2024, aanslagjaar 2025. Dit is geen beschikbaar inkomen of vermogen.",
    proposedSource: "statbel",
  },
  {
    id: "activeVatEnterprises",
    label: "Actieve btw-plichtige ondernemingen",
    shortLabel: "Actieve ondernemingen",
    unit: "ondernemingen",
    decimals: 0,
    description: "Aantal actieve btw-plichtige ondernemingen op 31 december 2025, naar locatie van de hoofdzetel. Momentopname op basis van NACE-BEL 2025; geen jaarlijkse tijdreeks en geen telling van vestigingen of werklocaties.",
    proposedSource: "statbel",
  },
  {
    id: "netCommutingBalance",
    label: "Netto pendelsaldo",
    shortLabel: "Pendelsaldo",
    unit: "personen",
    decimals: 0,
    description: "Verschil tussen het aantal werkenden met werkplaats in de gemeente en het aantal werkende inwoners. Positief betekent netto inkomende pendel. Statbel Census 2021; eenmalige momentopname.",
    proposedSource: "statbel",
  },
  {
    id: "localWorkplaceShare",
    label: "Werkenden die lokaal wonen",
    shortLabel: "Woont en werkt lokaal",
    unit: "%",
    decimals: 1,
    description: "Aandeel van alle werkenden met werkplaats in de gemeente dat ook in die gemeente woont (lokale werkenden gedeeld door alle werkenden met werkplaats in de gemeente). Statbel Census 2021; eenmalige momentopname.",
    proposedSource: "statbel",
  },
  {
    id: "adiMedianIncome",
    label: "Mediaan equivalent administratief beschikbaar inkomen",
    shortLabel: "Mediaan inkomen (ADI)",
    unit: "€ per persoon (equivalent)",
    decimals: 0,
    description: "Mediaan equivalent administratief beschikbaar inkomen, gecorrigeerd voor huishoudsamenstelling. Statbel ADI, 2020–2024; waarden met onvoldoende datakwaliteit zijn weggelaten. Herstappe is samengevoegd met Tongeren-Borgloon.",
    proposedSource: "statbel",
  },
  {
    id: "adiPovertyRisk",
    label: "Administratief armoederisico",
    shortLabel: "Armoederisico (ADI)",
    unit: "%",
    decimals: 1,
    description: "Percentage van de totale bevolking onder de administratieve armoededrempel (60% van de nationale mediaan). Dit is de gemeentelijke ADI-maatstaf en geen SILC-cijfer. Statbel, 2020–2024.",
    proposedSource: "statbel",
  },
  {
    id: "medianAge",
    label: "Mediane leeftijd",
    shortLabel: "Mediane leeftijd",
    unit: "jaar",
    decimals: 1,
    description: "Berekend uit de Statbel-leeftijdsverdeling op 1 januari 2026. Alle nationaliteits- en burgerlijke-staatcategorieën zijn per leeftijdsjaar opgeteld; bij een even inwonertal is het gemiddelde van de twee middelste leeftijden genomen.",
    proposedSource: "statbel",
  },
  {
    id: "nationalityAcquisitions",
    label: "Verwerving Belgische nationaliteit",
    shortLabel: "Belgische nationaliteit",
    unit: "personen/jaar",
    decimals: 0,
    description: "Aantal personen dat in de loop van het jaar de Belgische nationaliteit verwierf, per gemeente, 1992–2025. De Statbel-reeks omvat meerdere wettelijke routes en is niet gelijk aan uitsluitend naturalisaties; verliezen zijn niet inbegrepen.",
    proposedSource: "statbel",
  },
  {
    id: "nonBelgianResidents",
    label: "Inwoners zonder Belgische nationaliteit",
    shortLabel: "Niet-Belgische inwoners",
    unit: "personen",
    decimals: 0,
    description: "Aantal inwoners zonder Belgische nationaliteit op 1 januari. De historische gemeentelijke reeks is geharmoniseerd naar de huidige 565 gemeenten; dit meet nationaliteit, niet geboorteland of migratieachtergrond.",
    proposedSource: "statbel",
  },
  {
    id: "nonBelgianShare",
    label: "Aandeel inwoners zonder Belgische nationaliteit",
    shortLabel: "Aandeel niet-Belgisch",
    unit: "%",
    decimals: 1,
    description: "Percentage inwoners zonder Belgische nationaliteit op 1 januari, berekend als niet-Belgische inwoners gedeeld door de totale bevolking. De historische gemeentelijke reeks is geharmoniseerd naar de huidige 565 gemeenten; dit meet nationaliteit, niet geboorteland of migratieachtergrond.",
    proposedSource: "statbel",
  },
  {
    id: "belgianBackgroundResidents",
    label: "Inwoners met Belgische achtergrond",
    shortLabel: "Belgische achtergrond",
    unit: "personen",
    decimals: 0,
    description: "Aantal inwoners met de Belgische nationaliteit en Belgische achtergrond volgens Statbels administratieve herkomstindeling, op 1 januari. Gebaseerd op huidige/eerst geregistreerde nationaliteit en de eerst geregistreerde nationaliteit van beide ouders.",
    proposedSource: "statbel",
  },
  {
    id: "belgianBackgroundShare",
    label: "Aandeel inwoners met Belgische achtergrond",
    shortLabel: "Aandeel Belgische achtergrond",
    unit: "%",
    decimals: 1,
    description: "Aandeel van de totale bevolking met Belgische nationaliteit en Belgische achtergrond volgens Statbels administratieve herkomstindeling. Bij ontbrekende oudergegevens wordt Belgische achtergrond toegekend tenzij er aanwijzingen zijn voor buitenlandse achtergrond.",
    proposedSource: "statbel",
  },
  {
    id: "belgianForeignBackgroundResidents",
    label: "Belgische inwoners met buitenlandse achtergrond",
    shortLabel: "Belgische buitenlandse achtergrond",
    unit: "personen",
    decimals: 0,
    description: "Aantal inwoners met de Belgische nationaliteit maar een buitenlandse achtergrond volgens Statbels administratieve herkomstindeling. Dit omvat zowel personen met een buitenlandse eerst geregistreerde nationaliteit als personen met een of twee ouders met een buitenlandse eerst geregistreerde nationaliteit.",
    proposedSource: "statbel",
  },
  {
    id: "belgianForeignBackgroundShare",
    label: "Aandeel Belgische inwoners met buitenlandse achtergrond",
    shortLabel: "Aandeel Belgische buitenlandse achtergrond",
    unit: "%",
    decimals: 1,
    description: "Aandeel van de totale bevolking met de Belgische nationaliteit maar een buitenlandse achtergrond volgens Statbels administratieve herkomstindeling. Dit is geen rechtstreekse maat voor migratie, etniciteit of identiteit.",
    proposedSource: "statbel",
  },
  {
    id: "bornAbroadResidents",
    label: "Inwoners geboren buiten België",
    shortLabel: "Geboren buiten België",
    unit: "personen",
    decimals: 0,
    description: "Aantal inwoners dat buiten België geboren is, ongeacht de huidige nationaliteit of herkomstgroep. Dit is een afzonderlijke maatstaf en geen maat voor de volledige migratiegeschiedenis.",
    proposedSource: "statbel",
  },
  {
    id: "bornAbroadShare",
    label: "Aandeel inwoners geboren buiten België",
    shortLabel: "Aandeel geboren buiten België",
    unit: "%",
    decimals: 1,
    description: "Aandeel van de totale bevolking dat buiten België geboren is, ongeacht de huidige nationaliteit of herkomstgroep. Statbel, 2000–2026.",
    proposedSource: "statbel",
  },
  {
    id: "internalMigrationIn",
    label: "Binnenlandse verhuisbewegingen naar de gemeente",
    shortLabel: "Binnenlandse instroom",
    unit: "verhuisbewegingen/jaar",
    decimals: 0,
    description: "Aantal geregistreerde verhuisbewegingen vanuit een andere Belgische gemeente naar deze gemeente per kalenderjaar. Dit zijn bewegingen, geen unieke personen.",
    proposedSource: "statbel",
  },
  {
    id: "internalMigrationOut",
    label: "Binnenlandse verhuisbewegingen uit de gemeente",
    shortLabel: "Binnenlandse uitstroom",
    unit: "verhuisbewegingen/jaar",
    decimals: 0,
    description: "Aantal geregistreerde verhuisbewegingen vanuit deze gemeente naar een andere Belgische gemeente per kalenderjaar. Dit zijn bewegingen, geen unieke personen.",
    proposedSource: "statbel",
  },
  {
    id: "internalMigrationBalance",
    label: "Saldo binnenlandse verhuisbewegingen",
    shortLabel: "Saldo binnenlandse migratie",
    unit: "verhuisbewegingen/jaar",
    decimals: 0,
    description: "Binnenlandse instroom min binnenlandse uitstroom. Een positief saldo betekent dat meer mensen vanuit andere Belgische gemeenten naar de gemeente verhuisden dan omgekeerd.",
    proposedSource: "statbel",
  },
  {
    id: "internationalImmigration",
    label: "Internationale immigratie",
    shortLabel: "Internationale immigratie",
    unit: "migratiebewegingen/jaar",
    decimals: 0,
    description: "Aantal geregistreerde internationale immigratiebewegingen per kalenderjaar, inclusief klassieke immigratie, wijzigingen van register naar de gemeente en herinschrijvingen. Dit zijn bewegingen, geen unieke personen.",
    proposedSource: "statbel",
  },
  {
    id: "internationalEmigration",
    label: "Internationale emigratie",
    shortLabel: "Internationale emigratie",
    unit: "migratiebewegingen/jaar",
    decimals: 0,
    description: "Aantal geregistreerde internationale emigratiebewegingen per kalenderjaar, inclusief klassieke emigratie, wijzigingen van register uit de gemeente en ambtshalve schrappingen. Dit zijn bewegingen, geen unieke personen.",
    proposedSource: "statbel",
  },
  {
    id: "internationalMigrationBalance",
    label: "Saldo internationale migratie",
    shortLabel: "Saldo internationale migratie",
    unit: "migratiebewegingen/jaar",
    decimals: 0,
    description: "Internationale immigratie min internationale emigratie per kalenderjaar. De totalen omvatten de administratieve registerwijzigingen die Statbel in de bron opneemt.",
    proposedSource: "statbel",
  },
  {
    id: "dwellingStock",
    label: "Wonen · Kadastrale woongelegenheden",
    shortLabel: "Woongelegenheden",
    unit: "woongelegenheden",
    decimals: 0,
    description: "Aantal woongelegenheden volgens het kadastraal gebouwenbestand op 1 januari 2023–2026. Het gaat om kadastrale voorraad, niet uitsluitend bewoonde woningen.",
    proposedSource: "statbel",
  },
  {
    id: "apartmentShare",
    label: "Wonen · Aandeel appartementen",
    shortLabel: "Aandeel appartementen",
    unit: "%",
    decimals: 1,
    description: "Aandeel van alle kadastrale woongelegenheden dat zich in gebouwen met appartementen bevindt, volgens de Statbel-classificatie (2023–2026).",
    proposedSource: "statbel",
  },
  {
    id: "ownerOccupiedShare",
    label: "Wonen · Eigenaar-bewoonde woningen",
    shortLabel: "Eigenaar-bewoond",
    unit: "%",
    decimals: 1,
    description: "Aandeel bewoonde conventionele woningen dat door de eigenaar wordt bewoond, Census 2011 en 2021. De noemer is het totaal van bewoonde conventionele woningen; 2011 bevat ook de categorie 'niet aangegeven'.",
    proposedSource: "statbel",
  },
  {
    id: "renterShare",
    label: "Wonen · Aandeel huurwoningen",
    shortLabel: "Huurwoningen",
    unit: "%",
    decimals: 1,
    description: "Aandeel bewoonde conventionele woningen dat wordt gehuurd, Census 2011 en 2021. De noemer is het totaal van bewoonde conventionele woningen. In 2011 is ook een categorie 'niet aangegeven' opgenomen, waardoor eigendom en huur samen niet noodzakelijk 100% bedragen.",
    proposedSource: "statbel",
  },
  {
    id: "unoccupiedDwellingsShare",
    label: "Wonen · Niet-bewoonde conventionele woningen",
    shortLabel: "Niet-bewoonde woningen",
    unit: "%",
    decimals: 1,
    description: "Aandeel niet-bewoonde conventionele woningen in de totale conventionele woningvoorraad, Census 2011 en 2021. Dit is geen zuivere leegstandsgraad: ook tweede en seizoensverblijven kunnen meetellen.",
    proposedSource: "statbel",
  },
  {
    id: "newDwellingsPermitted",
    label: "Bouw · Nieuwe woongelegenheden vergund",
    shortLabel: "Vergunde woongelegenheden",
    unit: "woongelegenheden/jaar",
    decimals: 0,
    description: "Aantal woongelegenheden waarvoor een vergunning voor nieuwbouw van woongebouwen werd verleend, jaarlijkse Statbel-reeks 1996–2025. Vergunningen zijn geen voltooide woningen.",
    proposedSource: "statbel",
  },
  {
    id: "residentialRenovationPermits",
    label: "Bouw · Renovatievergunningen woongebouwen",
    shortLabel: "Woningrenovaties",
    unit: "gebouwen/jaar",
    decimals: 0,
    description: "Aantal woongebouwen waarvoor een renovatievergunning werd verleend, jaarlijkse Statbel-reeks 1996–2025. Dit telt vergunde gebouwen, niet het aantal woningen of voltooide renovaties.",
    proposedSource: "statbel",
  },
  {
    id: "medianHousePrice",
    label: "Vastgoed · Mediaanprijs huizen",
    shortLabel: "Mediaanprijs huizen",
    unit: "€ per woning",
    decimals: 0,
    description: "Mediaan verkoopprijs van huizen (exclusief appartementen), jaarlijkse Statbel-reeks 2010–2025. Ontbrekende of onderdrukt gepubliceerde waarden blijven leeg; gemeentelijke medianen worden niet opgeteld.",
    proposedSource: "statbel",
  },
  {
    id: "medianApartmentPrice",
    label: "Vastgoed · Mediaanprijs appartementen",
    shortLabel: "Mediaanprijs appartementen",
    unit: "€ per appartement",
    decimals: 0,
    description: "Mediaan verkoopprijs van appartementen, jaarlijkse Statbel-reeks 2010–2025. Statbel publiceert geen mediaan bij minder dan 16 geldige transacties; ontbrekende waarden blijven leeg.",
    proposedSource: "statbel",
  },
  {
    id: "carsPer1000",
    label: "Personenwagens per 1.000 inwoners",
    shortLabel: "Auto's per 1.000",
    unit: "personenwagens per 1.000 inwoners",
    decimals: 1,
    description: "Aantal personenwagens ingeschreven in de gemeente op 1 augustus, per 1.000 inwoners op 1 januari van hetzelfde jaar. Dit meet de plaats van inschrijving, niet noodzakelijk het autobezit of de gebruikslocatie van inwoners.",
    proposedSource: "statbel",
  },
  {
    id: "householdsWithoutCarPct",
    label: "Huishoudens zonder wagen",
    shortLabel: "Zonder wagen",
    unit: "%",
    decimals: 1,
    description: "Aandeel van alle huishoudens in de gemeente zonder aan het huishouden gekoppelde wagen, 2017–2025 (huishoudens zonder gekoppelde wagen gedeeld door alle huishoudens). Statbel DataLab-experimentele koppeling van Rijksregister, DIV en Belcotax; sommige salariswagens ontbreken, waardoor het autobezit licht onderschat kan zijn.",
    proposedSource: "statbel",
  },
  {
    id: "carsPerHousehold",
    label: "Gemiddeld aantal wagens per huishouden",
    shortLabel: "Wagens per huishouden",
    unit: "wagens per huishouden",
    decimals: 2,
    description: "Totaal aantal aan huishoudens gekoppelde wagens gedeeld door het aantal huishoudens, 2017–2025. Statbel DataLab-experimentele koppeling; niet alle bedrijfswagens zijn aan huishoudens toe te wijzen.",
    proposedSource: "statbel",
  },
  {
    id: "leadingListShare",
    label: "Aandeel grootste lijst",
    shortLabel: "Grootste lijst",
    unit: "%",
    decimals: 1,
    description: "Aandeel van de geldige stemmen voor de grootste lijst bij de Kamerverkiezingen van 2024.",
    proposedSource: "elections",
  },
];

const DERIVED_METRICS: Metric[] = [];
  {
    id: "leadingListShare",
    label: "Aandeel grootste lijst",
    shortLabel: "Grootste lijst",
    unit: "%",
    decimals: 1,
    description: "Aandeel van de geldige stemmen voor de grootste lijst bij de Kamerverkiezingen van 2024.",
    proposedSource: "elections",
  },
];

function buildSeries(m: Municipality, id: IndicatorId): SeriesPoint[] {
  if (id === "leadingListShare") {
    const result = getElectionResult(m.id, 2024);
    return result ? [{ year: 2024, value: result.leadingListShare }] : [];
  }
  if (id === "population") {
    const record = POPULATION_BY_MUNICIPALITY.get(m.id);
    return record
      ? POPULATION_YEARS.flatMap((year, index) => {
          const value = record.populationByYear[index];
          return value === undefined ? [] : [{ year, value }];
        })
      : [];
  }
  if (id === "density") {
    const record = POPULATION_DENSITY_BY_MUNICIPALITY.get(m.id);
    return record
      ? POPULATION_YEARS.flatMap((year, index) => {
          const value = record.densityByYear[index];
          return value === undefined ? [] : [{ year, value }];
        })
      : [];
  }
  if (id === "unemployment") {
    const record = RVA_BY_MUNICIPALITY.get(m.id);
    return record
      ? RVA_YEARS.flatMap((year, index) => {
          const value = record.jobSeekingFullUnemployedByYear[index];
          return value === undefined || value === null ? [] : [{ year, value }];
        })
      : [];
  }
  if (id === "income") {
    const record = INCOME_BY_MUNICIPALITY.get(m.id);
    return record ? [{ year: 2024, value: record.wealthIndex }] : [];
  }
  if (id === "activeVatEnterprises") {
    const value = getActiveVatEnterpriseCount(m.id);
    return value === undefined ? [] : [{ year: 2025, value }];
  }
  if (id === "netCommutingBalance") return getCommutingSeries(m.id, "netCommutingBalance");
  if (id === "localWorkplaceShare") return getCommutingSeries(m.id, "shareOfWorkplaceWorkersLivingLocallyPercent");
  if (id === "adiMedianIncome") return getADISeries(m.id, "medianIncome");
  if (id === "adiPovertyRisk") return getADISeries(m.id, "administrativePovertyRisk");
  if (id === "medianAge") {
    const record = AGE_BY_MUNICIPALITY.get(m.id);
    return record ? [{ year: 2026, value: record.medianAge }] : [];
  }
  if (id === "nationalityAcquisitions") {
    return getNationalityAcquisitionSeries(getMunicipalNationalityAcquisitions(m.id));
  }
  if (id === "nonBelgianResidents") {
    return getNationalityPopulationSeries(getMunicipalNationalityPopulation(m.id), "nonBelgian");
  }
  if (id === "nonBelgianShare") {
    return getNationalityPopulationSeries(getMunicipalNationalityPopulation(m.id), "share");
  }
  if (id === "belgianBackgroundResidents") {
    return getPopulationOriginSeries(getMunicipalPopulationOrigin(m.id), "belgianBackground");
  }
  if (id === "belgianBackgroundShare") {
    return getPopulationOriginSeries(getMunicipalPopulationOrigin(m.id), "belgianBackgroundShare");
  }
  if (id === "belgianForeignBackgroundResidents") {
    return getPopulationOriginSeries(getMunicipalPopulationOrigin(m.id), "belgianForeignBackground");
  }
  if (id === "belgianForeignBackgroundShare") {
    return getPopulationOriginSeries(getMunicipalPopulationOrigin(m.id), "belgianForeignBackgroundShare");
  }
  if (id === "bornAbroadResidents") {
    return getPopulationOriginSeries(getMunicipalPopulationOrigin(m.id), "bornAbroad");
  }
  if (id === "bornAbroadShare") {
    return getPopulationOriginSeries(getMunicipalPopulationOrigin(m.id), "bornAbroadShare");
  }
  if (id === "internalMigrationIn") {
    return getPopulationMovementSeries(getMunicipalPopulationMovement(m.id), "internalIn");
  }
  if (id === "internalMigrationOut") {
    return getPopulationMovementSeries(getMunicipalPopulationMovement(m.id), "internalOut");
  }
  if (id === "internalMigrationBalance") {
    return getPopulationMovementSeries(getMunicipalPopulationMovement(m.id), "internalBalance");
  }
  if (id === "internationalImmigration") {
    return getPopulationMovementSeries(getMunicipalPopulationMovement(m.id), "internationalIn");
  }
  if (id === "internationalEmigration") {
    return getPopulationMovementSeries(getMunicipalPopulationMovement(m.id), "internationalOut");
  }
  if (id === "internationalMigrationBalance") {
    return getPopulationMovementSeries(getMunicipalPopulationMovement(m.id), "internationalBalance");
  }
  if (id === "dwellingStock") {
    return HOUSING_STOCK_YEARS.flatMap((year) => {
      const value = getBuildingStockSummary(m.id, year)?.dwellings;
      return typeof value === "number" ? [{ year, value }] : [];
    });
  }
  if (id === "apartmentShare") {
    return HOUSING_STOCK_YEARS.flatMap((year) => {
      const value = getBuildingStockSummary(m.id, year)?.apartmentShare;
      return typeof value === "number" ? [{ year, value }] : [];
    });
  }
  if (id === "ownerOccupiedShare") {
    return HOUSING_CENSUS_YEARS.flatMap((year) => {
      const value = getHousingCensusSummary(m.id, year)?.ownerShare;
      return typeof value === "number" ? [{ year, value }] : [];
    });
  }
  if (id === "renterShare") {
    return HOUSING_CENSUS_YEARS.flatMap((year) => {
      const value = getHousingCensusSummary(m.id, year)?.renterShare;
      return typeof value === "number" ? [{ year, value }] : [];
    });
  }
  if (id === "unoccupiedDwellingsShare") {
    return HOUSING_CENSUS_YEARS.flatMap((year) => {
      const value = getHousingCensusSummary(m.id, year)?.unoccupiedShare;
      return typeof value === "number" ? [{ year, value }] : [];
    });
  }
  if (id === "newDwellingsPermitted") {
    return BUILDING_PERMIT_ANNUAL_YEARS.flatMap((year) => {
      const value = getBuildingPermitAnnual(m.id, year)?.residentialNewDwellings;
      return typeof value === "number" ? [{ year, value }] : [];
    });
  }
  if (id === "residentialRenovationPermits") {
    return BUILDING_PERMIT_ANNUAL_YEARS.flatMap((year) => {
      const value = getBuildingPermitAnnual(m.id, year)?.residentialRenovations;
      return typeof value === "number" ? [{ year, value }] : [];
    });
  }
  if (id === "medianHousePrice") {
    return REAL_ESTATE_ANNUAL_YEARS.flatMap((year) => {
      const value = getRealEstateAnnual(m.id, "allHouses", year)?.median;
      return typeof value === "number" ? [{ year, value }] : [];
    });
  }
  if (id === "medianApartmentPrice") {
    return REAL_ESTATE_ANNUAL_YEARS.flatMap((year) => {
      const value = getRealEstateAnnual(m.id, "apartments", year)?.median;
      return typeof value === "number" ? [{ year, value }] : [];
    });
  }
  if (id === "carsPer1000") return getPassengerCarsPer1000Series(m.id);
  if (id === "householdsWithoutCarPct") return getHouseholdCarOwnershipSeries(m.id, "householdsWithoutCarPct");
  if (id === "carsPerHousehold") return getHouseholdCarOwnershipSeries(m.id, "carsPerHousehold");
  return [];
}

const SERIES = new Map<string, SeriesPoint[]>();
for (const m of getMunicipalities()) {
  for (const ind of INDICATORS) SERIES.set(`${m.id}:${ind.id}`, buildSeries(m, ind.id));
}

export function getIndicatorYears(indicator: IndicatorId): number[] {
  if (indicator === "leadingListShare") return [2024];
  if (indicator === "population" || indicator === "density") return [...POPULATION_YEARS];
  if (indicator === "unemployment") return [...RVA_YEARS];
  if (indicator === "income") return [2024];
  if (indicator === "netCommutingBalance" || indicator === "localWorkplaceShare") return [2021];
  if (indicator === "activeVatEnterprises") return [2025];
  if (indicator === "medianAge") return [2026];
  if (indicator === "nationalityAcquisitions") return [...NATIONALITY_ACQUISITION_YEARS];
  if (indicator === "nonBelgianResidents" || indicator === "nonBelgianShare") return [...NATIONALITY_POPULATION_YEARS];
  if (indicator === "belgianBackgroundResidents" || indicator === "belgianBackgroundShare" || indicator === "belgianForeignBackgroundResidents" || indicator === "belgianForeignBackgroundShare" || indicator === "bornAbroadResidents" || indicator === "bornAbroadShare") return [...POPULATION_ORIGIN_YEARS];
  if (indicator === "internalMigrationIn" || indicator === "internalMigrationOut" || indicator === "internalMigrationBalance" || indicator === "internationalImmigration" || indicator === "internationalEmigration" || indicator === "internationalMigrationBalance") return [...POPULATION_MOVEMENT_YEARS];
  if (indicator === "adiMedianIncome" || indicator === "adiPovertyRisk") return [2020, 2021, 2022, 2023, 2024];
  if (indicator === "dwellingStock" || indicator === "apartmentShare") return [...HOUSING_STOCK_YEARS];
  if (indicator === "ownerOccupiedShare" || indicator === "renterShare" || indicator === "unoccupiedDwellingsShare") return [...HOUSING_CENSUS_YEARS];
  if (indicator === "newDwellingsPermitted" || indicator === "residentialRenovationPermits") return [...BUILDING_PERMIT_ANNUAL_YEARS];
  if (indicator === "medianHousePrice" || indicator === "medianApartmentPrice") return [...REAL_ESTATE_ANNUAL_YEARS];
  if (indicator === "carsPer1000") return [...VEHICLE_FLEET_YEARS];
  if (indicator === "householdsWithoutCarPct" || indicator === "carsPerHousehold") return [...HOUSEHOLD_CAR_OWNERSHIP_YEARS];
  return [...YEARS];
}

export function isRealIndicator(indicator: IndicatorId): boolean {
  return indicator === "leadingListShare" || indicator === "income" || indicator === "activeVatEnterprises" || indicator === "population" || indicator === "density" || indicator === "unemployment" || indicator === "medianAge" || indicator === "adiMedianIncome" || indicator === "adiPovertyRisk" || indicator === "nationalityAcquisitions" || indicator === "nonBelgianResidents" || indicator === "nonBelgianShare" || indicator === "belgianBackgroundResidents" || indicator === "belgianBackgroundShare" || indicator === "belgianForeignBackgroundResidents" || indicator === "belgianForeignBackgroundShare" || indicator === "bornAbroadResidents" || indicator === "bornAbroadShare" || indicator === "internalMigrationIn" || indicator === "internalMigrationOut" || indicator === "internalMigrationBalance" || indicator === "internationalImmigration" || indicator === "internationalEmigration" || indicator === "internationalMigrationBalance" || indicator === "dwellingStock" || indicator === "apartmentShare" || indicator === "ownerOccupiedShare" || indicator === "renterShare" || indicator === "unoccupiedDwellingsShare" || indicator === "newDwellingsPermitted" || indicator === "residentialRenovationPermits" || indicator === "medianHousePrice" || indicator === "medianApartmentPrice" || indicator === "carsPer1000" || indicator === "householdsWithoutCarPct" || indicator === "carsPerHousehold" || indicator === "netCommutingBalance" || indicator === "localWorkplaceShare";
}

export function getFiscalIncome(municipalityId: string): FiscalIncomeRecord | undefined {
  return INCOME_BY_MUNICIPALITY.get(municipalityId);
}

export function getPopulation(municipalityId: string): PopulationRecord | undefined {
  return POPULATION_BY_MUNICIPALITY.get(municipalityId);
}

export function getPopulationDensity(municipalityId: string): PopulationDensityRecord | undefined {
  return POPULATION_DENSITY_BY_MUNICIPALITY.get(municipalityId);
}

export function getAgeStructure(municipalityId: string): AgeStructureRecord | undefined {
  return AGE_BY_MUNICIPALITY.get(municipalityId);
}

export function getRvaUnemployment(municipalityId: string): RvaRecord | undefined {
  return RVA_BY_MUNICIPALITY.get(municipalityId);
}

export function getIndicators(): Indicator[] {
  return INDICATORS;
}

export function getIndicator(id: string | undefined): Indicator | undefined {
  return INDICATORS.find((i) => i.id === id);
}

export function getMetricInfo(id: MetricId): Metric {
  const found = INDICATORS.find((m) => m.id === id);
  if (!found) throw new Error(`Unknown metric: ${id}`);
  return found;
}

export function getSeries(municipalityId: string, indicator: IndicatorId): SeriesPoint[] {
  return SERIES.get(`${municipalityId}:${indicator}`) ?? [];
}

export function getValue(
  municipalityId: string,
  indicator: IndicatorId,
  year?: number,
): number | undefined {
  const availableYears = getIndicatorYears(indicator);
  const targetYear = year ?? availableYears[availableYears.length - 1] ?? LATEST_YEAR;
  return getSeries(municipalityId, indicator).find((p) => p.year === targetYear)?.value;
}

export function formatValue(metric: Pick<Metric, "decimals">, value: number | undefined): string {
  if (value === undefined) return "–";
  return new Intl.NumberFormat("nl-BE", {
    minimumFractionDigits: metric.decimals,
    maximumFractionDigits: metric.decimals,
  }).format(value);
}
