import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";
import { useCountUp } from "@/hooks/use-count-up";

interface StatCardProps {
  label: string;
  value: number;
  icon: LucideIcon;
  tint: string;
}

export function StatCard({ label, value, icon: Icon, tint }: StatCardProps) {
  const count = useCountUp(value);
  return (
    <div className="panel p-5 transition-shadow hover:shadow-md" aria-label={`${label}: ${value}`}>
      <div className="flex items-center justify-between">
        <p className="label-mono">{label}</p>
        <Icon className={cn("h-4 w-4", tint)} strokeWidth={1.75} />
      </div>
      <p className="mt-4 font-mono text-3xl font-bold tracking-tight">{count.toLocaleString()}</p>
    </div>
  );
}
