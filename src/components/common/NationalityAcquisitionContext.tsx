import { Panel } from "@/components/common/Panel";
import { SourceTag } from "@/components/common/SourceTag";
import { Sparkline } from "@/components/common/Sparkline";
import {
  getNationalityAcquisitionContext,
  getNationalityAcquisitionLatest,
  getNationalityAcquisitionSeries,
  NATIONALITY_ACQUISITION_METADATA,
  type Municipality,
} from "@/data";

const count = (value: number | undefined) => value === undefined ? "–" : value.toLocaleString("nl-BE");

/** Municipality counts with the published province, region and Belgium context. */
export function NationalityAcquisitionContext({ municipalities }: { municipalities: Municipality[] }) {
  if (municipalities.length === 0) return null;

  return (
    <Panel title="Verwerving van de Belgische nationaliteit" aside={<SourceTag source="statbel" status="actual" />}>
      <p className="mb-3 text-xs leading-relaxed text-muted-foreground">
        Aantal personen die in het kalenderjaar de Belgische nationaliteit verwierven. De sparkline toont de jaarlijkse evolutie sinds 1992.
      </p>
      <div className="grid gap-3 md:grid-cols-2">
        {municipalities.map((municipality) => {
          const context = getNationalityAcquisitionContext(municipality.id, municipality.province, municipality.region);
          const municipalLatest = getNationalityAcquisitionLatest(context.municipality);
          const provinceLatest = getNationalityAcquisitionLatest(context.province);
          const regionLatest = getNationalityAcquisitionLatest(context.region);
          const belgiumLatest = getNationalityAcquisitionLatest(context.belgium);
          const series = getNationalityAcquisitionSeries(context.municipality);

          return (
            <div key={municipality.id} className="rounded-sm border border-border bg-background p-3">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-[0.6875rem] text-muted-foreground">{municipality.name} · {municipalLatest?.year ?? 2025}</p>
                  <p className="mt-1 text-xl font-extrabold tabular-nums">{count(municipalLatest?.value)}</p>
                </div>
                <Sparkline series={series} />
              </div>
              <div className="mt-3 grid grid-cols-3 gap-2 border-t border-border pt-2">
                <div>
                  <p className="text-[0.5625rem] text-muted-foreground">{municipality.region === "Brussel" ? "Provincie (n.v.t.)" : `Provincie ${municipality.province}`}</p>
                  <p className="text-xs font-semibold tabular-nums">{count(provinceLatest?.value)}</p>
                </div>
                <div>
                  <p className="text-[0.5625rem] text-muted-foreground">Gewest {municipality.region}</p>
                  <p className="text-xs font-semibold tabular-nums">{count(regionLatest?.value)}</p>
                </div>
                <div>
                  <p className="text-[0.5625rem] text-muted-foreground">België</p>
                  <p className="text-xs font-semibold tabular-nums">{count(belgiumLatest?.value)}</p>
                </div>
              </div>
            </div>
          );
        })}
      </div>
      <p className="mt-3 text-[0.625rem] leading-relaxed text-muted-foreground">
        {NATIONALITY_ACQUISITION_METADATA.definition} {NATIONALITY_ACQUISITION_METADATA.scopeNote}
      </p>
      <a
        href={NATIONALITY_ACQUISITION_METADATA.sourceUrl}
        target="_blank"
        rel="noreferrer"
        className="mt-2 inline-flex text-[0.625rem] font-medium text-primary underline underline-offset-2"
      >
        Statbel · nationaliteitswijzigingen 1992–2025
      </a>
    </Panel>
  );
}
