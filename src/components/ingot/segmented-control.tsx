"use client";

import * as React from "react";
import * as ToggleGroupPrimitive from "@radix-ui/react-toggle-group";

import { cn } from "@/lib/utils";

type SegmentedControlProps = {
  options: string[];
  defaultValue?: string;
  value?: string;
  onChange?: (value: string) => void;
  className?: string;
  style?: React.CSSProperties;
  "aria-label"?: string;
};

// Adapted from Ingot UI's Loopo segmented control (Radix ToggleGroup with a sliding
// thumb), re-skinned with the Scoreline token contract. The active item cannot be
// toggled off: clicking it keeps the value.
function SegmentedControl({ options, defaultValue, value: valueProp, onChange, className, style, ...props }: SegmentedControlProps) {
  const [inner, setInner] = React.useState(defaultValue ?? options[0] ?? "");
  const value = valueProp ?? inner;
  const index = Math.max(0, options.indexOf(value));

  return (
    <ToggleGroupPrimitive.Root
      type="single"
      data-slot="segmented-control"
      value={value}
      onValueChange={(v) => {
        if (!v) return;
        setInner(v);
        onChange?.(v);
      }}
      className={cn("relative inline-grid h-9 rounded-md border border-border bg-surface p-0.5", className)}
      style={{ gridTemplateColumns: `repeat(${options.length}, minmax(0, 1fr))`, ...style }}
      {...props}
    >
      <span
        aria-hidden="true"
        data-slot="segmented-control-thumb"
        className="absolute inset-y-0.5 left-0.5 rounded-[4px] border border-border bg-card shadow-[0_1px_2px_oklch(.1_0_0/.08)] transition-transform duration-200 ease-[var(--ease-out)] motion-reduce:transition-none"
        style={{ width: `calc((100% - 4px) / ${options.length})`, transform: `translateX(${index * 100}%)` }}
      />
      {options.map((option) => (
        <ToggleGroupPrimitive.Item
          key={option}
          value={option}
          data-slot="segmented-control-item"
          className="relative z-10 rounded-[4px] px-3 text-[13px] font-semibold text-muted-foreground outline-none transition-colors hover:text-foreground focus-visible:outline-2 focus-visible:outline-ring data-[state=on]:text-foreground"
        >
          {option}
        </ToggleGroupPrimitive.Item>
      ))}
    </ToggleGroupPrimitive.Root>
  );
}

export { SegmentedControl };
