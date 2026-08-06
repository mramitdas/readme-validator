import { useState } from "react";
import { Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

interface AddDownloadCardProps {
  onAdd: (url: string) => void;
  isPending: boolean;
}

export function AddDownloadCard({ onAdd, isPending }: AddDownloadCardProps) {
  const [url, setUrl] = useState("");

  const submit = () => {
    if (!url.trim()) return;
    onAdd(url.trim());
    setUrl("");
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Add a single download</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="flex flex-col gap-2 sm:flex-row">
          <Input
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter") submit();
            }}
            placeholder="https://example.com/video-slug/"
            aria-label="Video URL"
            maxLength={2048}
          />
          <Button onClick={submit} disabled={isPending || !url.trim()} className="shrink-0">
            <Plus className="size-4" />
            Add
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
