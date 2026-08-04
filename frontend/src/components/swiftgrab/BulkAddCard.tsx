import { useState } from "react";
import { ListPlus, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";

interface BulkAddCardProps {
  onAddAll: (urls: string[]) => void;
  isPending: boolean;
}

export function BulkAddCard({ onAddAll, isPending }: BulkAddCardProps) {
  const [value, setValue] = useState("");
  const urls = value
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Bulk add</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <Textarea
          value={value}
          onChange={(event) => setValue(event.target.value)}
          placeholder={"https://example.com/one/\nhttps://example.com/two/"}
          aria-label="Video URLs, one per line"
          rows={5}
          className="font-mono text-xs"
          maxLength={100000}
        />
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs text-muted-foreground">
            {urls.length} URL{urls.length === 1 ? "" : "s"}
          </span>
          <div className="flex gap-2">
            <Button variant="ghost" onClick={() => setValue("")} disabled={!value}>
              <X className="size-4" />
              Clear
            </Button>
            <Button
              onClick={() => {
                onAddAll(urls);
                setValue("");
              }}
              disabled={isPending || urls.length === 0}
            >
              <ListPlus className="size-4" />
              Add all
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
