<script setup>
import {computed, onMounted, onUnmounted, ref, watch} from "vue";
import {useRoute, useRouter} from "vue-router";
import {appTitle} from "@/composables/appTitle.js"
import StatusItem from "@/components/StatusItem.vue"
import {convertLinksToAnchors} from "@/utils/formatter";
import {useService} from "@/composables/useService.js";
import InfoRow from "@/components/InfoRow.vue";
import {coinFields, currentFields} from "@/composables/useFields.js";

const router = useRouter()
const route = useRoute()
const service = useService();

const obverse_index = service.infoFieldIndex('obverseimg.image');
const reverse_index = service.infoFieldIndex('reverseimg.image');

const props = defineProps({
  settings: {
    type: Object,
    required: true,
  },
  coin_id: {
    type: Number,
    required: false,
  },
  // 'stream': the details overlay of the stream layout. It leaves out the photos, already shown
  // behind it, and the status, shows only the basic fields until it is expanded, and loads
  // without the full-screen loading overlay because it follows the stream while it scrolls
  layout: String,
  // stream: show every field and the long texts, not only the basic fields
  expanded: Boolean,
});

const isStream = computed(() => props.layout === 'stream')

// The fields chosen for the open file, with a value; collapsed, the stream shows only the basic ones
const chosen = computed(() => currentFields.value
  .filter(item => coinFields[item.field] && (!isStream.value || props.expanded || item.basic))
  .map(item => coinFields[item.field].row(column => coinData.value[service.infoFieldIndex(column)], props.settings))
  .filter(row => row.value))
// The long texts go below the other fields
const rows = computed(() => chosen.value.filter(row => !row.html))
const texts = computed(() => chosen.value.filter(row => row.html))
// The rows fill the first column, then the second one
const half = computed(() => Math.ceil(rows.value.length / 2))

const coinData = ref([])
const coinId = ref(null)

onMounted(async () => {
  if (props.coin_id) {
    watch(
      () => props.coin_id,
      (newId) => {
        handleCoinIdChange(newId);
      },
      { immediate: true }
    );
  }
  else {
    const coin_id = route.params['id'];
    await handleCoinIdChange(coin_id);
  }
})

onUnmounted(async () => {
  const obverse_img = coinData.value[obverse_index];
  if (obverse_img)
    URL.revokeObjectURL(obverse_img);
  const reverse_img = coinData.value[reverse_index];
  if (reverse_img)
    URL.revokeObjectURL(reverse_img);

  appTitle.popTitle()
})

const handleCoinIdChange = async (newId) => {
  coinId.value = newId;
  const data = await service.getDetails(newId, !isStream.value, !isStream.value);
  // While scrolling the stream a slower answer for an earlier object can arrive last: drop it
  if (coinId.value !== newId)
    return;
  coinData.value = data;

  const obverse_img = coinData.value[obverse_index];
  if (obverse_img) {
    coinData.value[obverse_index] = URL.createObjectURL(obverse_img);
  }
  const reverse_img = coinData.value[reverse_index];
  if (reverse_img) {
    coinData.value[reverse_index] = URL.createObjectURL(reverse_img);
  }

  appTitle.pushTitle(coinData.value[0], true)
}
</script>

<template>
  <v-container class="pa-1">
    <v-row density="compact">
      <div class="text-headline-small pb-1">{{ coinData[0] }}</div>
    </v-row>
    <v-row density="compact" class="photos" v-if="!isStream">
      <v-img :src="coinData[obverse_index]"
            width="150"
            class="cursor-pointer"
            @click="router.push('/images/' + coinId)" />
      <v-img :src="coinData[reverse_index]"
            width="150"
            class="cursor-pointer"
            @click="router.push('/images/' + coinId)" />
    </v-row>
  </v-container>

  <v-container>
    <dl>
      <v-row density="compact">
        <v-col cols="12" md="6">
          <v-row density="compact">
            <InfoRow v-if="!isStream" :title="settings.fields['status']">
              <StatusItem :status="coinData[service.infoFieldIndex('status')]" :statuses="settings.statuses" statusPresentation="icon_text" class="font-weight-bold" />
            </InfoRow>
            <InfoRow v-for="row in rows.slice(0, half)" :title="row.title" :value="row.value" />
          </v-row>
        </v-col>

        <v-col cols="12" md="6">
          <v-row density="compact">
            <InfoRow v-for="row in rows.slice(half)" :title="row.title" :value="row.value" />
          </v-row>
        </v-col>
      </v-row>
    </dl>
  </v-container>

  <v-container v-show="texts.length || !isStream || expanded">
    <template v-for="text in texts">
      <v-col tag="dt" cols="12" sm="3" class="text-medium-emphasis">
        {{ text.title }}
      </v-col>
      <p v-html="text.html"></p>
    </template>

    <template v-if="(!isStream || expanded) && coinData[service.infoFieldIndex('subject')]">
      <v-col tag="dt" cols="12" sm="3" class="text-medium-emphasis">
        {{ settings.fields['subject'] }}
      </v-col>
      <p v-html="convertLinksToAnchors(coinData[service.infoFieldIndex('subject')])"></p>
    </template>
  </v-container>
</template>

<style scoped>
.v-row--density-compact {
    --v-col-gap-x: 8px;
    --v-col-gap-y: 0px;
}
.photos {
  --v-col-gap-x: 4px;
  --v-col-gap-y: 4px;
}
</style>
