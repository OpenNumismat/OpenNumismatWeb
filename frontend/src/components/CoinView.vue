<script setup>
import {computed, onMounted, onUnmounted, ref, watch} from "vue";
import {useRoute, useRouter} from "vue-router";
import {appTitle} from "@/composables/appTitle.js"
import i18n from '@/i18n'
import StatusItem from "@/components/StatusItem.vue"
import {convertFraction, convertLinksToAnchors, dSys, nSys, formatYear} from "@/utils/formatter";
import {useService} from "@/composables/useService.js";
import InfoRow from "@/components/InfoRow.vue";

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
const basicFields = ['value', 'year', 'mintage', 'material']
const showField = (field) => !isStream.value || props.expanded || basicFields.includes(field)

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
            <InfoRow
              v-if="showField('region')"
              :title="settings.fields['region']"
              :value="coinData[service.infoFieldIndex('region')]"
            />
            <InfoRow
              v-if="showField('country')"
              :title="settings.fields['country']"
              :value="coinData[service.infoFieldIndex('country')]"
            />
            <InfoRow
              v-if="showField('period')"
              :title="settings.fields['period']"
              :value="coinData[service.infoFieldIndex('period')]"
            />
            <InfoRow
              v-if="showField('ruler')"
              :title="settings.fields['ruler']"
              :value="coinData[service.infoFieldIndex('ruler')]"
            />
            <InfoRow
                v-if="coinData[service.infoFieldIndex('value')] || coinData[service.infoFieldIndex('unit')]"
                :title="i18n.global.t('Denomination')"
            >
              {{ convertFraction(props.settings.convert_fraction, coinData[service.infoFieldIndex('value')]) }}
              {{ coinData[service.infoFieldIndex('unit')] }}
            </InfoRow>
            <InfoRow
              v-if="showField('type')"
              :title="settings.fields['type']"
              :value="coinData[service.infoFieldIndex('type')]"
            />
            <InfoRow
              v-if="showField('series')"
              :title="settings.fields['series']"
              :value="coinData[service.infoFieldIndex('series')]"
            />
            <InfoRow
              v-if="showField('subjectshort')"
              :title="settings.fields['subjectshort']"
              :value="coinData[service.infoFieldIndex('subjectshort')]"
            />

            <InfoRow
                v-if="coinData[service.infoFieldIndex('issuedate')]"
                :title="settings.fields['issuedate']"
            >
              {{ dSys(coinData[service.infoFieldIndex('issuedate')]) }}
            </InfoRow>
            <InfoRow
                v-else-if="coinData[service.infoFieldIndex('year')]"
                :title="settings.fields['year']"
            >
              {{ formatYear(props.settings.enable_bc, coinData[service.infoFieldIndex('year')]) }}
            </InfoRow>

            <InfoRow
              v-if="coinData[service.infoFieldIndex('mintage')]"
              :title="settings.fields['mintage']"
              :value="nSys(coinData[service.infoFieldIndex('mintage')])"
            />
            <InfoRow
              :title="settings.fields['material']"
              :value="coinData[service.infoFieldIndex('material')]"
            />

            <InfoRow
                v-if="showField('mint') && coinData[service.infoFieldIndex('mint')] && coinData[service.infoFieldIndex('mintmark')]"
                :title="settings.fields['mint']"
            >
              {{ coinData[service.infoFieldIndex('mint')] }} ({{ coinData[service.infoFieldIndex('mintmark')] }})
            </InfoRow>
            <InfoRow
                v-else-if="showField('mint') && coinData[service.infoFieldIndex('mint')]"
                :title="settings.fields['mint']"
            >
              {{ coinData[service.infoFieldIndex('mint')] }}
            </InfoRow>
            <InfoRow
                v-else-if="showField('mintmark') && coinData[service.infoFieldIndex('mintmark')]"
                :title="settings.fields['mintmark']"
            >
              {{ coinData[service.infoFieldIndex('mintmark')] }}
            </InfoRow>
          </v-row>
        </v-col>

        <v-col cols="12" md="6">
          <v-row density="compact">
            <InfoRow
              v-if="showField('grade')"
              :title="settings.fields['grade']"
              :value="coinData[service.infoFieldIndex('grade')]"
            />
            <InfoRow
              v-if="showField('storage')"
              :title="settings.fields['storage']"
              :value="coinData[service.infoFieldIndex('storage')]"
            />
            <InfoRow
              v-if="showField('condition')"
              :title="settings.fields['condition']"
              :value="coinData[service.infoFieldIndex('condition')]"
            />
            <InfoRow
              v-if="showField('quantity')"
              :title="settings.fields['quantity']"
              :value="coinData[service.infoFieldIndex('quantity')]"
            />
            <InfoRow
              v-if="coinData[service.infoFieldIndex('paydate')] && showField('paydate')"
              :title="settings.fields['paydate']"
              :value="dSys(coinData[service.infoFieldIndex('paydate')])"
            />
            <InfoRow
              v-if="coinData[service.infoFieldIndex('payprice')] && showField('payprice')"
              :title="settings.fields['payprice']"
              :value="nSys(coinData[service.infoFieldIndex('payprice')])"
            />
            <template v-if="coinData[service.infoFieldIndex('payinfo')] && showField('payinfo')">
              <v-col tag="dt" cols="12" sm="3" class="text-medium-emphasis">
                {{ settings.fields['payinfo'] }}
              </v-col>
              <p v-html="convertLinksToAnchors(coinData[service.infoFieldIndex('payinfo')])"></p>
            </template>
          </v-row>
        </v-col>
      </v-row>
    </dl>
  </v-container>

  <v-container v-show="showField('note')">
    <template v-if="coinData[service.infoFieldIndex('features')]">
      <v-col tag="dt" cols="12" sm="3" class="text-medium-emphasis">
        {{ settings.fields['features'] }}
      </v-col>
      <p v-html="convertLinksToAnchors(coinData[service.infoFieldIndex('features')])"></p>
    </template>

    <template v-if="coinData[service.infoFieldIndex('note')]">
      <v-col tag="dt" cols="12" sm="3" class="text-medium-emphasis">
        {{ settings.fields['note'] }}
      </v-col>
      <p v-html="convertLinksToAnchors(coinData[service.infoFieldIndex('note')])"></p>
    </template>

    <template v-if="coinData[service.infoFieldIndex('subject')]">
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
