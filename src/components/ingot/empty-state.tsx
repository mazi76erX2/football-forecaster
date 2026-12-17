import * as React from "react";

import { cn } from "@/lib/utils";

// Adapted from Ingot UI's Loopo empty state, re-skinned with the Scoreline token
// contract and a ReactNode icon so it can use the app's existing icon set.
function EmptyState({
  icon,
  title,
  description,
  action,
  className,
  ...props
}: Omit<React.ComponentProps<"div">, "title"> & {
  icon?: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div
      data-slot="empty-state"
      className={cn("flex w-full flex-col items-center rounded-[10px] border border-border bg-card px-6 py-12 text-center", className)}
      {...props}
    >
      {icon && (
        <span className="mb-4 flex size-12 items-center justify-center rounded-lg border border-border bg-surface text-brand">
          {icon}
        </span>
      )}
      <h3 className="text-[17px] font-bold tracking-[-0.01em] text-foreground">{title}</h3>
      <p className="mt-1.5 max-w-72 text-[13px] leading-relaxed text-muted-foreground">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export { EmptyState };
