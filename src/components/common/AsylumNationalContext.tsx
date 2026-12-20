import { Panel } from "@/components/common/Panel";
import { SourceTag } from "@/components/common/SourceTag";
import { Sparkline } from "@/components/common/Sparkline";
import {
  ASYLUM_METADATA,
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
    </Panel>
  );
}
