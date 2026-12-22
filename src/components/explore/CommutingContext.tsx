import type { Municipality } from "@/data";
import {
  COMMUTING_METADATA,
  getCommutingMunicipality,
} from "@/data";
import { SourceTag } from "@/components/common/SourceTag";

const integerFormat = new Intl.NumberFormat("nl-BE", { maximumFractionDigits: 0 });
const percentFormat = new Intl.NumberFormat("nl-BE", {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

function count(value: number): string {
  return integerFormat.format(value);
}

function Metric({ label, value, detail }: { label: string; value: string; detail?: string }) {
  return (
    <div className="min-w-0 rounded-sm border border-border bg-card p-3">
      <div className="text-lg font-semibold tabular-nums">{value}</div>
      <div className="text-[11px] text-muted-foreground">{label}</div>
      {detail && <div className="mt-0.5 text-[11px] text-muted-foreground">{detail}</div>}
    </div>
  );
}

export default function CommutingContext({ municipality }: { municipality: Municipality }) {
  const record = getCommutingMunicipality(municipality.id);
  if (!record) return null;

  const balance = record.netCommutingBalance;
  const balanceLabel = balance > 0
    ? "Netto inkomende pendel"
    : balance < 0
      ? "Netto uitgaande pendel"
      : "Pendelsaldo in evenwicht";
  const signedBalance = (balance > 0 ? "+" : "") + count(balance);

  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between gap-3">
        <h3 className="text-sm font-semibold">Woon-werkverkeer</h3>
        <span className="text-[11px] text-muted-foreground">Statbel Census · 2021</span>
      </div>

      <div className="rounded-lg border border-border/60 bg-card/40 p-3">
        <div className="mb-3 flex items-baseline justify-between gap-2">
          <h4 className="text-xs font-semibold tracking-wide text-foreground">Werkplaats en woonplaats</h4>
          <a
            href={COMMUTING_METADATA.sourcePageUrl}
            target="_blank"
            rel="noreferrer"
            className="text-[11px] font-medium text-primary underline-offset-2 hover:underline"
          >
            Statbel-bron
          </a>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <Metric label={balanceLabel} value={signedBalance} />
          <Metric
            label="Werkenden die lokaal wonen"
            value={percentFormat.format(record.shareOfWorkplaceWorkersLivingLocallyPercent) + "%"}
            detail={count(record.localWorkers) + " van " + count(record.workersAtWorkplace) + " werkenden"}
          />
          <Metric label="Werkende inwoners" value={count(record.employedResidents)} />
          <Metric label="Werkenden met werkplaats hier" value={count(record.workersAtWorkplace)} />
        </div>

        {record.workplaceNotAssignedToMunicipality > 0 && (
          <p className="mt-3 text-[11px] leading-relaxed text-muted-foreground">
            Voor {count(record.workplaceNotAssignedToMunicipality)} werkende inwoners kon de werkplaats niet op gemeentelijk niveau worden toegewezen. Die aantallen zijn niet verdeeld of geïmputeerd.
          </p>
        )}
        <p className="mt-2 text-[11px] leading-relaxed text-muted-foreground">
          {COMMUTING_METADATA.methodologyNote} {COMMUTING_METADATA.limitation}
        </p>
        <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[11px]">
          <a href={COMMUTING_METADATA.sourceWorkbookUrl} target="_blank" rel="noreferrer" className="font-medium text-primary underline-offset-2 hover:underline">
            Excel-bron
          </a>
          <a href={COMMUTING_METADATA.methodologyUrl} target="_blank" rel="noreferrer" className="font-medium text-primary underline-offset-2 hover:underline">
            Methodologie
          </a>
        </div>
        <SourceTag source="statbel" status="actual" className="mt-2 block" />
      </div>
    </section>
  );
}
