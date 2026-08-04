interface StatPillProps {
  label: string;
  value: number;
  tone?: "default" | "primary" | "success" | "danger";
}

const toneClasses: Record<NonNullable<StatPillProps["tone"]>, string> = {
  default: "text-foreground",
  primary: "text-primary",
  success: "text-success",
  danger: "text-destructive",
};

export function StatPill({ label, value, tone = "default" }: StatPillProps) {
  return (
    <div className="flex min-w-[5.5rem] flex-col rounded-lg border border-border bg-card px-3 py-2">
      <span className={`text-lg font-semibold leading-none ${toneClasses[tone]}`}>{value}</span>
      <span className="mt-1 text-[11px] uppercase tracking-wide text-muted-foreground">
        {label}
      </span>
    </div>
  );
}
