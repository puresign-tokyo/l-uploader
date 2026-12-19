import { ref } from "vue";
import { useBackendUrl } from "~/composables/Settings";

export function useReplayDownload() {
  const backendUrl = useBackendUrl();
  const downloading = ref(false);

  async function downloadReplay(
    replayId: string | null,
    fallbackFilename: string | null,
  ) {
    if (!replayId || downloading.value) return;

    downloading.value = true;
    try {
      const response = await fetch(`${backendUrl}/replays/${replayId}/file`, {
        headers: { "L-Uploader-Replay-Download": "1" },
        cache: "no-store",
        redirect: "error",
      });
      if (!response.ok) {
        throw new Error(`Replay download failed (${response.status})`);
      }

      const disposition = response.headers.get("Content-Disposition");
      const filename = disposition?.match(/filename="([^"]+)"/i)?.[1];
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement("a");
      link.href = url;
      link.download = filename ?? fallbackFilename ?? `replay-${replayId}.rpy`;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } finally {
      downloading.value = false;
    }
  }

  return { downloadReplay, downloading };
}
