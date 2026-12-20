import { Panel } from "@/components/common/Panel";
import { SourceTag } from "@/components/common/SourceTag";
import { Sparkline } from "@/components/common/Sparkline";
import {
  getNationalityPopulationContext,
  getNationalityPopulationLatest,
  getNationalityPopulationSeries,
  NATIONALITY_POPULATION_METADATA,
  type Municipality,
} from "@/data";

const count = (value: number | undefined) => value === undefined ? "–" : value.toLocaleString("nl-BE");
const share = (value: number | undefined) => value === undefined
  ? "–"
  : `${value.toLocaleString("nl-BE", { minimumFractionDigits: 1, maximumFractionDigits: 1 })}%`;

export function NationalityPopulationContext({ municipalities }: { municipalities: Municipality[] }) {
  if (municipalities.length === 0) return null;

  return (
    <Panel title="Inwoners zonder Belgische nationaliteit" aside={<SourceTag source="statbel" status="actual" />}>
      <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
        Bevolking op 1 januari. Het aandeel is het aantal inwoners zonder Belgische nationaliteit gedeeld door de totale bevolking.
      </p>
      <div className="grid gap-3 md:grid-cols-2">
        {municipalities.map((municipality) => {
          const context = getNationalityPopulationContext(municipality.id, municipality.province, municipality.region);
          const municipalCount = getNationalityPopulationLatest(context.municipality, "nonBelgian");
          const municipalShare = getNationalityPopulationLatest(context.municipality, "share");
          const provinceCount = getNationalityPopulationLatest(context.province, "nonBelgian");
          const provinceShare = getNationalityPopulationLatest(context.province, "share");
          const regionCount = getNationalityPopulationLatest(context.region, "nonBelgian");
          const regionShare = getNationalityPopulationLatest(context.region, "share");
          const communityCount = getNationalityPopulationLatest(context.community, "nonBelgian");
          const communityShare = getNationalityPopulationLatest(context.community, "share");
          const belgiumCount = getNationalityPopulationLatest(context.belgium, "nonBelgian");
          const belgiumShare = getNationalityPopulationLatest(context.belgium, "share");

          return (
            <div key={municipality.id} className="rounded-sm border border-border bg-background p-3">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-[0.6875rem] text-muted-foreground">{municipality.name} · {municipalCount?.year ?? 2026}</p>
                  <p className="mt-1 text-xl font-extrabold tabular-nums">{count(municipalCount?.value)}</p>
                  <p className="text-xs font-semibold tabular-nums text-muted-foreground">{share(municipalShare?.value)} van de inwoners</p>
                </div>
                <Sparkline series={getNationalityPopulationSeries(context.municipality, "share")} />
              </div>
              <div className="mt-3 grid grid-cols-2 gap-x-3 gap-y-2 border-t border-border pt-2">
                <div>
                  <p className="text-[0.5625rem] text-muted-foreground">{municipality.region === "Brussel" ? "Provincie (n.v.t.)" : `Provincie ${municipality.province}`}</p>
                  <p className="text-xs font-semibold tabular-nums">{count(provinceCount?.value)} · {share(provinceShare?.value)}</p>
                </div>
                <div>
                  <p className="text-[0.5625rem] text-muted-foreground">Gewest {municipality.region}</p>
                  <p className="text-xs font-semibold tabular-nums">{count(regionCount?.value)} · {share(regionShare?.value)}</p>
                </div>
                {context.community && (
                  <div>
                    <p className="text-[0.5625rem] text-muted-foreground">Duitstalige Gemeenschap</p>
                    <p className="text-xs font-semibold tabular-nums">{count(communityCount?.value)} · {share(communityShare?.value)}</p>
                  </div>
                )}
                <div>
                  <p className="text-[0.5625rem] text-muted-foreground">België</p>
                  <p className="text-xs font-semibold tabular-nums">{count(belgiumCount?.value)} · {share(belgiumShare?.value)}</p>
                </div>
              </div>
            </div>
          );
        })}
      </div>
      <p className="mt-3 text-[0.625rem] leading-relaxed text-muted-foreground">
        {NATIONALITY_POPULATION_METADATA.definition} {NATIONALITY_POPULATION_METADATA.municipalBoundaryNote} {NATIONALITY_POPULATION_METADATA.communityNote}
      </p>
      <a
        href={NATIONALITY_POPULATION_METADATA.sourceUrl}
        target="_blank"
        rel="noreferrer"
        className="mt-2 inline-flex text-[0.625rem] font-medium text-primary underline underline-offset-2"
      >
        Statbel · bevolking naar nationaliteit 1992–2026
      </a>
    </Panel>
  );
}
