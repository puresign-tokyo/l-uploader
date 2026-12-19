<template>
  <v-main>
    <v-container>
      <v-card
        class="my-8 px-6 py-4"
        elevation="4"
        :style="{
          borderLeft: '8px solid var(--border-color)',
          backgroundColor: 'var(--v-theme-surface)',
          alignItems: 'stretch',
          minHeight: '170px',
          minWidth: '0',
        }"
      >
        <v-card-title class="text-h6 font-weight-bold mb-2">
          {{ i18nT("pages.index.template.welcome.title") }}
        </v-card-title>

        <v-card-text class="text-body-1">
          <I18nT keypath="pages.index.template.welcome.contents.text" tag="p">
            <template #br>
              <br />
            </template>
            <template #shanghai_alice>
              <a
                href="https://www16.big.or.jp/~zun/"
                target="_blank"
                rel="noopener noreferrer"
              >
                {{
                  i18nT(
                    "pages.index.template.welcome.contents.tags.shanghai_alice",
                  )
                }}
              </a>
            </template>
          </I18nT>
        </v-card-text>

        <v-card-actions class="mt-3">
          <v-row dense>
            <v-col cols="12" md="auto">
              <v-btn
                to="/NewPost"
                color="primary"
                variant="elevated"
                prepend-icon="mdi-upload"
              >
                {{ i18nT("pages.index.template.welcome.buttons.new_post") }}
              </v-btn>
            </v-col>

            <v-col cols="12" md="auto">
              <v-btn
                to="/About#explain-replay-path"
                color="secondary"
                variant="outlined"
                prepend-icon="mdi-information-outline"
              >
                {{ i18nT("pages.index.template.welcome.buttons.replay_path") }}
              </v-btn>
            </v-col>
          </v-row>
        </v-card-actions>

        <v-divider class="my-4" />

        <v-card-subtitle
          class="text-subtitle-2 font-weight-medium text-grey-darken-1"
        >
          {{ i18nT("pages.index.template.welcome.latest_updates.title") }}
        </v-card-subtitle>

        <v-list density="compact" class="px-2">
          <v-list-item v-for="(item, index) in release.changes" :key="index">
            <v-list-item-content>
              <v-list-item-title>{{ item }}</v-list-item-title>
            </v-list-item-content>
          </v-list-item>
        </v-list>
      </v-card>

      <ClientOnly>
        <v-row class="mb-1">
          <v-col cols="12" md="4">
            <div class="d-flex align-center">
              <v-text-field
                v-model="inputedTag"
                :label="
                  i18nT(
                    'pages.index.template.search_components.tag_search.title',
                  )
                "
                :placeholder="
                  i18nT(
                    'pages.index.template.search_components.tag_search.place_holder',
                  )
                "
                dense
                :rules="[validateOptionalTag]"
                :counter="Number(config.optionalTagLengthLimit)"
              />
              <v-btn
                icon="mdi-magnify"
                :aria-label="i18nT('pages.index.template.search_components.tag_search.title')"
                class="ml-2"
                variant="tonal"
                size="small"
                style="position: relative; top: -10px"
                @click="applyTag"
              />
            </div>
          </v-col>
          <v-col cols="12" md="4">
            <v-select
              v-model="selectedGame"
              :items="Object.keys(dropMenuGames)"
              :label="
                i18nT(
                  'pages.index.template.search_components.gamename_search.title',
                )
              "
              hide-details
              outlined
            />
          </v-col>

          <v-col cols="12" md="4">
            <v-select
              v-model="selectedCategory"
              :items="Object.keys(dropMenuCategories)"
              :label="
                i18nT(
                  'pages.index.template.search_components.category_search.title',
                )
              "
              hide-details
              outlined
            />
          </v-col>
        </v-row>

        <template v-if="!loadingReplayMeta && !loadingReplayCounts">
          <component
            v-for="replay in replays"
            :key="replay.replay_id"
            :is="ReplayTable"
            :replayTable="getReplayTable(replay.game_id)(replay)"
            @confirmDelete="openDeleteDialog"
            @confirmShare="openShareDialog"
            @downloadError="openSnackBar({ success: false })"
          />
          <v-pagination
            class="d-flex"
            v-model="replayPagination"
            :length="replayPaginationLimit"
            rounded="circle"
          />
        </template>
        <div v-else class="d-flex align-center justify-center">
          <v-progress-circular color="#8255C8" indeterminate />
        </div>
      </ClientOnly>
    </v-container>

    <!-- 削除ダイアログ -->
    <DeleteDialog
      :filename="pendingDeleteItem.filename"
      :replay_id="pendingDeleteItem.replay_id"
      v-model="deleteDialog"
      @result="openSnackBar"
    />

    <!-- 共有ダイアログ -->
    <ShareDialog
      :user_name="pendingShareItem.user_name"
      :upload_comment="pendingShareItem.upload_comment"
      :game_name="pendingShareItem.game_name"
      :filename="pendingShareItem.filename"
      :replay_id="pendingShareItem.replay_id"
      v-model="shareDialog"
      @result="openSnackBar"
    />

    <!-- スナックバー -->
    <v-snackbar v-model="snackbar.visible" :color="snackbar.color">
      {{ snackbar.message }}
      <template #actions>
        <v-btn variant="outlined" @click="snackbar.visible = false">
          {{ i18nT("pages.index.template.snack_bar.close") }}
        </v-btn>
      </template>
    </v-snackbar>
  </v-main>
</template>

<script setup>
import { ref, watch } from "vue";
import { useDisplay } from "vuetify";
import { ClientOnly } from "#components";
import { useI18n, useRoute, useRouter } from "#imports";
import { useBackendUrl } from "~/composables/Settings";
import { useRuntimeConfig } from "#imports";

import ReplayTable from "~/components/ReplayTable.vue";
import DeleteDialog from "~/components/Dialogs/DeleteDialog.vue";
import ShareDialog from "~/components/Dialogs/ShareDialog.vue";

import { ErrorTable } from "~/composables/Games/Error";
import { Th06Table } from "~/composables/Games/Th06";
import { Th06cTable } from "~/composables/Games/Th06c";
import { Th06ncTable } from "~/composables/Games/Th06nc";
import { Th07Table } from "~/composables/Games/Th07";
import { Th08Table } from "~/composables/Games/Th08";
import { Th09Table } from "~/composables/Games/Th09";
import { Th10Table } from "~/composables/Games/Th10";
import { Th11Table } from "~/composables/Games/Th11";
import { Th12Table } from "~/composables/Games/Th12";
import { Th13Table } from "~/composables/Games/Th13";
import { Th14Table } from "~/composables/Games/Th14";
import { Th15Table } from "~/composables/Games/Th15";
import { Th16Table } from "~/composables/Games/Th16";
import { Th17Table } from "~/composables/Games/Th17";
import { Th18Table } from "~/composables/Games/Th18";
import { Th20Table } from "~/composables/Games/Th20";

import { Th95Table } from "~/composables/Games/Th95";
import { Th125Table } from "~/composables/Games/Th125";
import { Th128Table } from "~/composables/Games/Th128";
import { Th143Table } from "~/composables/Games/Th143";
import { Th165Table } from "~/composables/Games/Th165";
import { AlcoTable } from "~/composables/Games/Alco";

import { Releases } from "~/composables/ReleaseNotes";

const replays = ref([]);
const display = useDisplay();
const loadingReplayMeta = ref(true);
const loadingReplayCounts = ref(true);
const deleteDialog = ref(false);
const shareDialog = ref(false);
const config = useRuntimeConfig().public;
const backendUrl = useBackendUrl();
const { t: i18nT, locale } = useI18n();
const route = useRoute();
const router = useRouter();

const snackbar = ref({
  visible: false,
  message: "",
  color: "success",
});

async function openSnackBar(payload) {
  snackbar.value.color = payload.success ? "success" : "error";
  snackbar.value.message =
    payload.message ??
    (payload.success
      ? i18nT("pages.index.scripts.open_snack_bar.payload.success")
      : i18nT("pages.index.scripts.open_snack_bar.payload.error"));
  snackbar.value.visible = true;
  if (payload.page_reload) {
    await onPageChanged(replayPagination.value);
  }
}

const pendingDeleteItem = ref({});
const pendingShareItem = ref({});

const replayPaginationLimit = ref(1);

const release = ref(Releases()[0]);

// 日付整形
const formatDate = (iso) =>
  new Intl.DateTimeFormat("ja-JP", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
    timeZone: "Asia/Tokyo",
  }).format(new Date(iso));

const dropMenuGames = {
  全作品: "all",
  東方紅魔郷: "th6",
  東方紅魔郷C: "th6c",
  東方紅魔郷NC: "th6nc",
  東方妖々夢: "th7",
  東方永夜抄: "th8",
  東方花映塚: "th9",
  東方文花帖: "th95",
  東方風神録: "th10",
  黄昏酒場: "alco",
  東方地霊殿: "th11",
  東方星蓮船: "th12",
  ダブルスポイラー: "th125",
  妖精大戦争: "th128",
  東方神霊廟: "th13",
  東方輝針城: "th14",
  弾幕アマノジャク: "th143",
  東方紺珠伝: "th15",
  東方天空璋: "th16",
  秘封ナイトメアダイアリー: "th165",
  東方鬼形獣: "th17",
  東方虹龍洞: "th18",
  東方錦上京: "th20",
};

const dropMenuCategories = {
  全て: "all",
  クリア: "clear",
  スコアタ: "score_run",
  ノーボム: "no_bomb",
  ノーミス: "no_miss",
  その他: "others",
};

const defaultReplayQuery = {
  game_id: "all",
  category: "all",
  optional_tag: "",
  page: 1,
};
const gameLabelByValue = Object.fromEntries(
  Object.entries(dropMenuGames).map(([label, value]) => [value, label]),
);
const categoryLabelByValue = Object.fromEntries(
  Object.entries(dropMenuCategories).map(([label, value]) => [value, label]),
);

const getQueryValue = (value) => (Array.isArray(value) ? value[0] : value);

const parseReplayQuery = (query) => {
  const queryGameId = getQueryValue(query.game_id);
  const queryCategory = getQueryValue(query.category);
  const optionalTag = getQueryValue(query.optional_tag);
  const page = Number(getQueryValue(query.page));

  return {
    game_id:
      gameLabelByValue[queryGameId] === undefined
        ? defaultReplayQuery.game_id
        : queryGameId,
    category:
      categoryLabelByValue[queryCategory] === undefined
        ? defaultReplayQuery.category
        : queryCategory,
    optional_tag:
      typeof optionalTag === "string" &&
      optionalTag.length <= Number(config.optionalTagLengthLimit)
        ? optionalTag
        : defaultReplayQuery.optional_tag,
    page: Number.isInteger(page) && page >= 1 ? page : defaultReplayQuery.page,
  };
};

const initialReplayQuery = parseReplayQuery(route.query);
const replayPagination = ref(initialReplayQuery.page);
const selectedGame = ref(gameLabelByValue[initialReplayQuery.game_id]);
const selectedCategory = ref(categoryLabelByValue[initialReplayQuery.category]);
const inputedTag = ref(initialReplayQuery.optional_tag);
const selectedTag = ref(initialReplayQuery.optional_tag);

let skipNextFilterWatch = false;
let skipNextPaginationWatch = false;
let lastFetchedReplayQueryKey = "";

const replayQueryKey = (query) =>
  JSON.stringify({
    game_id: query.game_id,
    category: query.category,
    optional_tag: query.optional_tag,
    page: query.page,
  });

const buildReplayQuery = (page = replayPagination.value) => ({
  game_id: dropMenuGames[selectedGame.value],
  category: dropMenuCategories[selectedCategory.value],
  optional_tag: selectedTag.value,
  page,
});

const replaceReplayQuery = async (page = replayPagination.value) => {
  await router.replace({ query: buildReplayQuery(page) });
};

const pushReplayQuery = async (page = replayPagination.value) => {
  await router.push({ query: buildReplayQuery(page) });
};

const applyParsedReplayQuery = (parsedQuery) => {
  const nextGame = gameLabelByValue[parsedQuery.game_id];
  const nextCategory = categoryLabelByValue[parsedQuery.category];
  const filtersWillChange =
    selectedGame.value !== nextGame ||
    selectedCategory.value !== nextCategory ||
    selectedTag.value !== parsedQuery.optional_tag;
  const paginationWillChange = replayPagination.value !== parsedQuery.page;

  if (filtersWillChange) {
    skipNextFilterWatch = true;
  }
  if (paginationWillChange) {
    skipNextPaginationWatch = true;
  }

  selectedGame.value = nextGame;
  selectedCategory.value = nextCategory;
  inputedTag.value = parsedQuery.optional_tag;
  selectedTag.value = parsedQuery.optional_tag;
  replayPagination.value = parsedQuery.page;
};

// コンポーネントの取得
const tableComponents = {
  th6: Th06Table,
  th6c: Th06cTable,
  th6nc: Th06ncTable,
  th7: Th07Table,
  th8: Th08Table,
  th9: Th09Table,
  th10: Th10Table,
  th11: Th11Table,
  th12: Th12Table,
  th13: Th13Table,
  th14: Th14Table,
  th15: Th15Table,
  th16: Th16Table,
  th17: Th17Table,
  th18: Th18Table,
  th20: Th20Table,

  th95: Th95Table,
  th125: Th125Table,
  th128: Th128Table,
  th143: Th143Table,
  th165: Th165Table,
  alco: AlcoTable,
};

const validateOptionalTag = (value) =>
  value.length <= Number(config.optionalTagLengthLimit) ||
  i18nT("pages.index.scripts.validation.string_length_limit_exceed", {
    string_length_limit: Number(config.optionalTagLengthLimit),
  });

const getReplayTable = (gameId) => {
  return tableComponents[gameId] ?? ErrorTable;
};

const buildCommonParams = () => ({
  game_id: dropMenuGames[selectedGame.value],
  category: dropMenuCategories[selectedCategory.value],
  optional_tag: selectedTag.value,
});

async function fetchReplayCounts() {
  loadingReplayCounts.value = true;
  const params = new URLSearchParams(buildCommonParams());
  try {
    const countData = await $fetch(
      `${backendUrl}/replays/count?${params.toString()}`,
      {
        method: "get",
        server: false,
      },
    );
    replayPaginationLimit.value = Math.max(
      1,
      Math.floor((Number(countData.count) - 1) / Number(config.postsPerPage)) +
        1,
    );
  } catch (error) {
    console.error(error);
    replayPagination.value = 1;
    await openSnackBar({ success: false, message: String(error) });
  } finally {
    loadingReplayCounts.value = false;
  }
}

async function fetchReplays(page) {
  loadingReplayMeta.value = true;
  const params = new URLSearchParams({
    order: "desc",
    page: String(page - 1),
    ...buildCommonParams(),
  });
  try {
    const replaysData = await $fetch(
      `${backendUrl}/replays?${params.toString()}`,
      {
        method: "get",
        server: false,
      },
    );
    replays.value = replaysData.map((item) => ({
      ...item,
      uploaded_at: formatDate(item.uploaded_at),
    }));
  } catch (error) {
    console.error(error);
    replays.value = [];
    await openSnackBar({ success: false, message: String(error) });
  } finally {
    loadingReplayMeta.value = false;
  }
}

async function refreshReplays(page) {
  await fetchReplayCounts();
  const normalizedPage =
    page > replayPaginationLimit.value ? defaultReplayQuery.page : page;
  if (normalizedPage !== page || normalizedPage !== replayPagination.value) {
    if (replayPagination.value !== normalizedPage) {
      skipNextPaginationWatch = true;
    }
    replayPagination.value = normalizedPage;
    await replaceReplayQuery(normalizedPage);
  }
  await fetchReplays(normalizedPage);
  lastFetchedReplayQueryKey = replayQueryKey(buildReplayQuery(normalizedPage));
}

await refreshReplays(replayPagination.value);

async function onPageChanged(newPage) {
  await refreshReplays(newPage);
}

const applyTag = () => {
  if (inputedTag.value.length <= Number(config.optionalTagLengthLimit)) {
    selectedTag.value = inputedTag.value;
  } else {
    openSnackBar({
      success: false,
      message: i18nT(
        "pages.index.scripts.validation.string_length_limit_exceed",
        {
          string_length_limit: Number(config.optionalTagLengthLimit),
        },
      ),
    });
  }
};

watch([selectedTag, selectedGame, selectedCategory], async () => {
  if (skipNextFilterWatch) {
    skipNextFilterWatch = false;
    return;
  }
  if (replayPagination.value !== defaultReplayQuery.page) {
    skipNextPaginationWatch = true;
  }
  replayPagination.value = defaultReplayQuery.page;
  await pushReplayQuery(defaultReplayQuery.page);
});

watch(locale, () => {
  onPageChanged(replayPagination.value);
});

watch(replayPagination, async (newPage) => {
  if (skipNextPaginationWatch) {
    skipNextPaginationWatch = false;
    return;
  }
  await pushReplayQuery(newPage);
});

watch(
  () => route.query,
  (query) => {
    const parsedQuery = parseReplayQuery(query);
    const parsedQueryKey = replayQueryKey(parsedQuery);
    applyParsedReplayQuery(parsedQuery);
    if (parsedQueryKey === lastFetchedReplayQueryKey) {
      return;
    }
    onPageChanged(parsedQuery.page);
  },
);

// ダイアログ操作
function openDeleteDialog(payload) {
  pendingDeleteItem.value = payload;
  deleteDialog.value = true;
}

function openShareDialog(payload) {
  pendingShareItem.value = payload;
  shareDialog.value = true;
}
</script>

<style scoped>
.custom-v-list-item-subtitle {
  font-size: 0.75rem;
}
.custom-v-list-item-title {
  white-space: normal;
  text-overflow: unset;
  overflow-wrap: break-word;
  word-break: break-word;
}
</style>
