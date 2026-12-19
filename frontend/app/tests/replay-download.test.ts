import { flushPromises } from "@vue/test-utils";
import { mountSuspended } from "@nuxt/test-utils/runtime";
import { expect, it, vi } from "vitest";
import ReplayTable from "../components/ReplayTable.vue";
import { Th06Table } from "../composables/Games/Th06";
import ReplayDetail from "../pages/replays/[replay_id].vue";

const { api, replayId } = vi.hoisted(() => ({
  api: "http://localhost:8088",
  replayId: "123",
}));

vi.mock("~/composables/Settings", () => ({
  useBackendUrl: () => api,
}));
const replay = {
  replay_id: replayId,
  game_id: "th6",
  filename: "th6_ud007b.rpy",
  user_name: "Player",
  uploaded_at: "2026-01-01T00:00:00Z",
  upload_comment: "",
  category: "clear",
  optional_tag: "",
  replay_meta: {
    name: "Player",
    shot_type: "ReimuA",
    difficulty: "1",
    total_score: "0",
    timestamp: "2026-01-01",
    slowdown: "0",
    replay_type: "full_game",
    stage_details: [
      {
        stage: "1",
        score: null,
        power: null,
        lives: null,
        bombs: null,
        rank: null,
      },
    ],
  },
} satisfies Parameters<typeof Th06Table>[0];

vi.mock("#build/fetch", () => ({ $fetch: async () => replay }));

const cases = [
  {
    name: "詳細ページ",
    buttonComponent: "VFab",
    mount: () =>
      mountSuspended(ReplayDetail, {
        route: `/replays/${replayId}`,
        global: {
          stubs: {
            VMain: { template: "<main><slot /></main>" },
            VSnackbar: true,
            DeleteDialog: true,
            ShareDialog: true,
          },
        },
      }),
  },
  {
    name: "一覧カード",
    buttonComponent: "VBtn",
    mount: () => {
      const table = Th06Table(replay);
      const image = table.game_meta.img;
      return mountSuspended(ReplayTable, {
        props: {
          replayTable: {
            ...table,
            game_meta: {
              ...table.game_meta,
              img: { ...image, img: image.full },
            },
          },
        },
      });
    },
  },
];

it.each(cases)(
  "$name から契約どおりのヘッダでリプレイを取得して保存する",
  async ({ buttonComponent, mount }) => {
    const filename = "th6_server.rpy";
    const fetchMock = vi.fn().mockResolvedValue(
      new Response("replay contents", {
        headers: {
          "Content-Disposition": `attachment; filename="${filename}"`,
        },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);
    vi.stubGlobal(
      "URL",
      class extends URL {
        static override createObjectURL = vi.fn(() => "blob:replay-download");
        static override revokeObjectURL = vi.fn();
      },
    );
    const save = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});

    const wrapper = await mount();

    try {
      expect(
        wrapper.find(`a[href="${api}/replays/${replayId}/file"]`).exists(),
      ).toBe(false);
      const downloadButton = wrapper
        .findAllComponents({ name: buttonComponent })
        .find((button) => button.props("icon") === "mdi-tray-arrow-down");
      if (!downloadButton) throw new Error("Download button missing");
      await downloadButton.get("button").trigger("click");
      await flushPromises();

      expect(fetchMock).toHaveBeenCalledExactlyOnceWith(
        `${api}/replays/${replayId}/file`,
        {
          headers: { "L-Uploader-Replay-Download": "1" },
          cache: "no-store",
          redirect: "error",
        },
      );
      expect(save).toHaveBeenCalledOnce();
      expect(save.mock.contexts[0]).toHaveProperty("download", filename);
    } finally {
      wrapper.unmount();
    }
  },
);
