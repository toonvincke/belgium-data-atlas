import { Panel } from "@/components/common/Panel";
import { SourceTag } from "@/components/common/SourceTag";
import { Sparkline } from "@/components/common/Sparkline";
import {
  ASYLUM_METADATA,
  FEDASIL_RECEPTION_ANNUAL,
  FEDASIL_RECEPTION_LATEST,
  FEDASIL_RECEPTION_METADATA,
  getFedasilCapacitySeries,
  getFedasilOccupancySeries,
  getAsylumApplicationSeries,
  getAsylumLatest,
  getAsylumRecognitionSeries,
} from "@/data";

const number = (value: number) => value.toLocaleString("nl-BE");

/** National asylum statistics shown as context, never as municipal estimates. */
export function AsylumNationalContext() {
  const latest = getAsylumLatest();
  return (
    <Panel title="Asiel en internationale bescherming · België" aside={<SourceTag source="asylum" status="actual" />}>
      <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
        Nationale context voor de geselecteerde gemeenten. Deze cijfers zijn niet beschikbaar op gemeentelijk niveau en worden dus niet aan een gemeente toegeschreven.
      </p>
      <div className="grid gap-3 md:grid-cols-2">
        <div className="rounded-sm border border-border bg-background p-3">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-[0.6875rem] text-muted-foreground">Verzoekers om internationale bescherming · 2025</p>
              <p className="mt-1 text-xl font-extrabold tabular-nums">{number(latest.applications.totalPersons)}</p>
            </div>
            <Sparkline series={getAsylumApplicationSeries()} />
          </div>
          <div className="mt-2 grid grid-cols-2 gap-2 text-[0.6875rem]">
            <p><span className="text-muted-foreground">Eerste verzoeken</span><br/><strong className="tabular-nums">{number(latest.applications.firstApplications)}</strong></p>
            <p><span className="text-muted-foreground">Volgende verzoeken</span><br/><strong className="tabular-nums">{number(latest.applications.subsequentApplications)}</strong></p>
          </div>
          <p className="mt-2 text-[0.5625rem] text-subtle">Jaarreeks 2016–2025 · DVZ · personen · lijn: totaal aantal verzoekers</p>
        </div>
        <div className="rounded-sm border border-border bg-background p-3">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-[0.6875rem] text-muted-foreground">Personen met een CGVS-beslissing · 2025</p>
              <p className="mt-1 text-xl font-extrabold tabular-nums">{number(latest.decisions.totalPersons)}</p>
            </div>
            <Sparkline series={getAsylumRecognitionSeries()} />
          </div>
          <ul className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 text-[0.6875rem]">
            <li className="flex justify-between gap-2"><span className="text-muted-foreground">Vluchtelingenstatus</span><strong className="tabular-nums">{number(latest.decisions.refugeeStatus)}</strong></li>
            <li className="flex justify-between gap-2"><span className="text-muted-foreground">Subsidiaire bescherming</span><strong className="tabular-nums">{number(latest.decisions.subsidiaryProtection)}</strong></li>
            <li className="flex justify-between gap-2"><span className="text-muted-foreground">Negatieve uitkomsten*</span><strong className="tabular-nums">{number(latest.decisions.refusals)}</strong></li>
            <li className="flex justify-between gap-2"><span className="text-muted-foreground">Tussenbeslissingen</span><strong className="tabular-nums">{number(latest.decisions.intermediaryDecisions)}</strong></li>
            <li className="col-span-2 flex justify-between gap-2"><span className="text-muted-foreground">Status beëindigd/ingetrokken</span><strong className="tabular-nums">{number(latest.decisions.statusEndedOrRevoked)}</strong></li>
          </ul>
          <p className="mt-2 text-[0.5625rem] text-subtle">Jaarreeks 2019–2025 · CGVS · personen · lijn: verleende bescherming</p>
        </div>
      </div>
      <p className="mt-3 text-[0.625rem] leading-relaxed text-muted-foreground">
        * Negatieve uitkomsten omvatten onontvankelijke en kennelijk ongegronde verzoeken en weigeringen van beide beschermingsstatussen. {ASYLUM_METADATA.methodologyNote} {ASYLUM_METADATA.geographyNote}
      </p>
      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[0.625rem]">
        <a href={ASYLUM_METADATA.applicationSourceUrl} target="_blank" rel="noreferrer" className="font-medium text-primary underline underline-offset-2">DVZ · jaarstatistieken 2016–2025</a>
        <a href={ASYLUM_METADATA.decisionSourceUrl} target="_blank" rel="noreferrer" className="font-medium text-primary underline underline-offset-2">CGVS · asielstatistieken december 2025</a>
      </div>
      <div className="mt-4 border-t border-border pt-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="text-sm font-semibold">Fedasil-opvangnetwerk · België</h3>
          <span className="text-[0.625rem] text-muted-foreground">Momentopname · 1 december 2026</span>
        </div>
        <p className="mt-1 text-[0.625rem] leading-relaxed text-muted-foreground">
          Deze cijfers beschrijven het volledige nationale netwerk van Fedasil en partnerorganisaties. Ze zijn niet beschikbaar per gemeente of gewest en worden niet aan de geselecteerde gemeente toegeschreven.
        </p>
        <div className="mt-3 grid gap-3 md:grid-cols-2">
          <div className="rounded-sm border border-border bg-background p-3">
            <p className="text-[0.625rem] text-muted-foreground">Opvangplaatsen · 1 december 2026</p>
            <p className="mt-1 text-xl font-extrabold tabular-nums">{number(FEDASIL_RECEPTION_LATEST.capacity)}</p>
            <div className="mt-2 grid grid-cols-2 gap-2 text-[0.6875rem]">
              <p><span className="text-muted-foreground">Opgevangen personen</span><br/><strong className="tabular-nums">{number(FEDASIL_RECEPTION_LATEST.occupiedPersons)}</strong></p>
              <p><span className="text-muted-foreground">Bezettingsgraad</span><br/><strong className="tabular-nums">{FEDASIL_RECEPTION_LATEST.occupancyRate}%</strong></p>
            </div>
            <p className="mt-2 text-[0.5625rem] text-subtle">{FEDASIL_RECEPTION_LATEST.collectiveCentres} collectieve centra</p>
          </div>
          <div className="rounded-sm border border-border bg-background p-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="text-[0.625rem] text-muted-foreground">Jaarlijkse evolutie · 1 januari</p>
                <p className="mt-1 text-base font-bold tabular-nums">{number(FEDASIL_RECEPTION_ANNUAL.at(-1)!.capacity)} plaatsen</p>
                <p className="text-[0.625rem] text-muted-foreground">{FEDASIL_RECEPTION_ANNUAL.at(-1)!.occupancyRate}% bezetting in 2026</p>
              </div>
              <Sparkline series={getFedasilCapacitySeries()} />
            </div>
            <div className="mt-2 flex items-center justify-between gap-2">
              <span className="text-[0.5625rem] text-muted-foreground">Bezettingsgraad 2022–2026</span>
              <Sparkline series={getFedasilOccupancySeries()} />
            </div>
            <div className="mt-2 grid grid-cols-5 gap-1 border-t border-border pt-2">
              {FEDASIL_RECEPTION_ANNUAL.map((row) => (
                <div key={row.year} className="text-center">
                  <p className="text-[0.5625rem] text-muted-foreground">{row.year}</p>
                  <p className="text-[0.625rem] font-semibold tabular-nums">{row.occupancyRate}%</p>
                </div>
              ))}
            </div>
          </div>
        </div>
        <p className="mt-2 text-[0.5625rem] leading-relaxed text-muted-foreground">
          De historische reeks gebruikt 1 januari als referentiedatum. De meest recente momentopname gebruikt 1 december 2026; vergelijk deze niet alsof het dezelfde meetdatum is.
        </p>
        <a href={FEDASIL_RECEPTION_METADATA.sourcePdfUrl} target="_blank" rel="noreferrer" className="mt-2 inline-flex text-[0.625rem] font-medium text-primary underline underline-offset-2">
          Fedasil · opvangnetwerk op 1 december 2026
        </a>
      </div>
    </Panel>
  );
}
