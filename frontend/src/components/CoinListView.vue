<script setup>
import {computed, nextTick, onActivated, onMounted, onUnmounted, ref, watch} from "vue";
import {useRouter} from "vue-router";
import StatusItem from "@/components/StatusItem.vue"
import { imagePresentation, statusPresentation, currentLayout, savedFilters, openedFile } from "@/composables/useSettings";
import { useEventListener, useMediaQuery, useResizeObserver } from "@vueuse/core";
import {convertFraction, formatYear} from "@/utils/formatter.js";
import {useService} from "@/composables/useService.js";
import FilterItem from "@/components/FilterItem.vue";
import SortItem from "@/components/SortItem.vue";
import CoinView from "@/components/CoinView.vue";
import i18n from "@/i18n";

const router = useRouter()
const service = useService();

const images = ref({})
const coinsList = ref([])
const searchVal = ref(null)
const sortedBy = ref(null)
const reverseSort = ref(false)
const selectedStatus = ref(null)
const selectedCountry = ref(null)
const selectedYear = ref(null)
const selectedSeries = ref(null)
const selectedType = ref(null)
const selectedPeriod = ref(null)
const selectedMint = ref(null)
const fields = ref([])
const collectionFilters = ref({})

const props = defineProps({
  settings: {
    type: Object,
    required: true,
  },
  // 'phone', 'tablet' or 'stream'
  layout: {
    type: String,
    default: 'phone',
  },
});
const emit = defineEmits(['openMenu'])

onMounted(async () => {
  watch(imagePresentation,async () => {
    await clearImages();
    if (imagePresentation.value === 'image' && props.settings.type && !isStream.value) {
      await loadImages();
    }
    await loadStreamImages();
  })
})
onUnmounted(async () => {
  clearTimeout(buttonsTimer);
  await clearImages();
})

const onOpenFile = async () => {
  await clearImages();

  const saved = savedFilters.value[openedFile.value] || {};
  selectedStatus.value = saved.status ?? null
  selectedCountry.value = saved.country ?? null
  selectedYear.value = saved.year ?? null
  selectedSeries.value = saved.series ?? null
  selectedType.value = saved.type ?? null
  selectedPeriod.value = saved.period ?? null
  selectedMint.value = saved.mint ?? null

  const ret = await loadCoins()
  if (ret) {
    coinsList.value = ret.coinsList;
    collectionFilters.value = ret.collectionFilters;
  }

  // The stream shows full photos, loaded page by page, so it needs no previews
  if (imagePresentation.value === 'image' && !isStream.value) {
    await loadImages();
  }

  fields.value = ['title',]
  if (collectionFilters.value['status'].length > 1)
    fields.value.push('status')
  if (collectionFilters.value['country'].length > 1)
    fields.value.push('country')
  if (collectionFilters.value['year'].length > 1)
    fields.value.push('year')
  if (collectionFilters.value['series'].length > 1)
    fields.value.push('series')
  if (collectionFilters.value['type'].length > 1)
    fields.value.push('type')
  if (collectionFilters.value['period'].length > 1)
    fields.value.push('period')
}

function base64ToBlobImage(base64) {
  const byteString = atob(base64);
  const uint8Array = Uint8Array.from(byteString, c => c.charCodeAt(0));

  return new Blob([uint8Array], { type: 'image/webp' });
}

const loadImages = async () => {
  const coin_images = await service.loadImages()
  coin_images.forEach((coin_image) => {
    // A coin without a preview image would otherwise get a broken blob URL
    if (!coin_image[1])
      return;
    let blob;
    if (typeof coin_image[1] === 'string')
      blob = base64ToBlobImage(coin_image[1]);
    else
      blob = new Blob([coin_image[1]], { type: 'image/webp' });
    images.value[coin_image[0]] = URL.createObjectURL(blob);
  });
}

const clearImages = async () => {
  Object.values(images.value).forEach(value => {
    URL.revokeObjectURL(value);
  });
  images.value = {}
  clearStreamImages()
}

const clearStreamImages = () => {
  Object.values(streamImages.value).flat().forEach(url => {
    if (url)
      URL.revokeObjectURL(url);
  });
  streamImages.value = {}
}

// Stream layout: one object per screen, filters and details as toggled overlays
const isStream = computed(() => props.layout === 'stream')
const streamRef = ref(null)
const currentIndex = ref(0)
const filtersOpen = ref(false)
const infoOpen = ref(false)
// The grid of thumbnails over the stream, one reverse per object
const gridOpen = ref(false)
const gridRef = ref(null)
// coinId -> list of blob URLs; null when the coin has no photo, undefined while it is loading
const streamImages = ref({})

const currentCoinId = computed(() => coinsList.value[currentIndex.value]?.[0])

// Infinite scroll: render a page of objects and add the next one as the user nears the end
const STREAM_PAGE = 10
const streamCount = ref(STREAM_PAGE)
const streamCoins = computed(() => coinsList.value.slice(0, streamCount.value))

// Portrait stacks objects at their photo's height; landscape gives each one the full screen
const isPortrait = useMediaQuery('(orientation: portrait)')

// Photo types shown for each object, in order: stacked in portrait, side by side in landscape
const streamPhotoTypes = computed(() => {
  // The 'image' preview is a tiny thumbnail (e.g. 59x29), useless full screen: show both sides instead
  const type = imagePresentation.value === 'image' ? 'both' : imagePresentation.value;
  return type === 'both' ? ['reverse', 'obverse'] : [type];
})

const streamImage = (coinId) => streamImages.value[coinId]

const loadStreamImages = async () => {
  if (!isStream.value)
    return;

  // The grid shows every rendered object; the stream loads the ones around the current one
  // (portrait shows several at once), so they are ready before they scroll in
  const nearby = gridOpen.value ? streamCoins.value
    : streamCoins.value.slice(Math.max(currentIndex.value - 2, 0), currentIndex.value + 5)
  await Promise.all(nearby.map(async (coin) => {
    const id = coin[0];
    if (id in streamImages.value)
      return;

    streamImages.value[id] = undefined;
    const photos = await Promise.all(streamPhotoTypes.value.map(type => service.loadImage(id, type, window.innerHeight)));
    const urls = photos.filter(Boolean).map(img => URL.createObjectURL(new Blob([img], { type: 'image/webp' })));

    // Decode before showing, so the photos appear whole instead of being painted in
    await Promise.all(urls.map(url => {
      const probe = new Image();
      probe.src = url;
      return probe.decode().catch(() => {});
    }));
    streamImages.value[id] = urls.length ? urls : null;
  }));
}
watch([currentIndex, streamCoins, gridOpen], loadStreamImages)

// A grid thumbnail is the reverse of the stream photos, or the one photo there is
const gridImage = (coinId) => {
  const urls = streamImage(coinId);
  return urls?.[streamPhotoTypes.value.indexOf('reverse')] ?? urls?.[0];
}

// The grid adds a page whenever less than a screen of thumbnails is left below
const extendGrid = () => {
  const el = gridRef.value;
  if (el && el.scrollHeight - el.scrollTop - el.clientHeight < el.clientHeight && streamCount.value < coinsList.value.length)
    streamCount.value += STREAM_PAGE;
}
watch([gridOpen, streamCount], extendGrid, { flush: 'post' })

const onGridScroll = () => {
  showButtons();
  extendGrid();
}

// The grid stays rendered while it is closed, so it reopens as it was left, without the thumbnails
// fading in again. If the stream has since moved to an object that is not on screen there, it opens
// at that object
let gridLeftAt = -1

// The details have no place over the grid
const toggleGrid = async () => {
  infoOpen.value = false;
  if (gridOpen.value) {
    gridLeftAt = currentIndex.value;
    gridOpen.value = false;
    return;
  }
  gridOpen.value = true;
  await nextTick();
  const grid = gridRef.value;
  const current = grid?.children[currentIndex.value];
  if (!current || currentIndex.value === gridLeftAt)
    return;
  const gridRect = grid.getBoundingClientRect();
  const rect = current.getBoundingClientRect();
  if (rect.top < gridRect.top || rect.bottom > gridRect.bottom)
    current.scrollIntoView({ block: 'center' });
}

// New search results start the grid from the top
watch(coinsList, () => {
  if (gridRef.value)
    gridRef.value.scrollTop = 0;
}, { flush: 'post' })

// A tap on a thumbnail shows that object in the stream; with the filters open it only closes them.
// The stream gets there first, so the grid fades out straight into the right photo
const onGridItemClick = async (index) => {
  if (filtersOpen.value) {
    filtersOpen.value = false;
    return;
  }
  currentIndex.value = index;
  await scrollStreamTo(index);
  gridLeftAt = index;
  gridOpen.value = false;
}

// The current object is the one at the middle of the screen
const streamIndexAt = (el) => {
  const middle = el.scrollTop + el.clientHeight / 2;
  const items = el.children;
  let index = 0;
  while (index + 1 < items.length && items[index + 1].offsetTop <= middle)
    index++;
  return index;
}

// The corner buttons fade out a while after the stream stops scrolling and come back when it moves
const BUTTONS_HIDE_DELAY = 5000
const buttonsVisible = ref(true)
let buttonsTimer = null

const showButtons = () => {
  buttonsVisible.value = true;
  clearTimeout(buttonsTimer);
  buttonsTimer = setTimeout(() => buttonsVisible.value = false, BUTTONS_HIDE_DELAY);
}

// Moving the mouse or clicking brings them back too
useEventListener(window, ['mousemove', 'click'], () => {
  if (isStream.value)
    showButtons();
}, { passive: true })

// Closing an overlay brings the buttons back, they are the way to open it again
watch([filtersOpen, infoOpen], ([filters, info]) => {
  if (!filters && !info)
    showButtons();
})

const onStreamScroll = () => {
  showButtons();
  const index = streamIndexAt(streamRef.value);
  if (index === currentIndex.value)
    return;

  currentIndex.value = index;
  // Filters get out of the way once the user moves on; the details follow the current object instead
  filtersOpen.value = false;

  if (index >= streamCount.value - 3)
    streamCount.value += STREAM_PAGE;
}

const scrollStreamTo = async (index) => {
  await nextTick();
  if (streamRef.value)
    streamRef.value.scrollTop = streamRef.value.children[index]?.offsetTop ?? 0;
}

// After a rotation the photos change layout (stacked or side by side): bring the current object back
watch(isPortrait, async () => {
  if (isStream.value)
    await scrollStreamTo(currentIndex.value);
})

// KeepAlive detaches the DOM (e.g. while the photo viewer is open), which loses the scroll position
onActivated(() => {
  if (isStream.value)
    scrollStreamTo(currentIndex.value);
})

// Switching between the phone list and the stream keeps the collection open: the stream starts
// from the first object with its overlays closed, and each view loads its own images.
// The filters, shown in the list, just disappear instead of sliding away as an overlay
const layoutSwitching = ref(false)
watch(isStream, async () => {
  layoutSwitching.value = true;
  nextTick(() => layoutSwitching.value = false);
  currentIndex.value = 0;
  streamCount.value = STREAM_PAGE;
  filtersOpen.value = false;
  infoOpen.value = false;
  gridOpen.value = false;
  await clearImages();
  if (imagePresentation.value === 'image' && props.settings.type && !isStream.value)
    await loadImages();
  await loadStreamImages();
})

// The details overlay shows only the basic fields until the user expands it, and then every field
// and the long texts, for every object
const infoExpanded = ref(false)
const infoOverlayRef = ref(null)
const infoContentRef = ref(null)

const toggleInfoExpanded = () => {
  infoExpanded.value = !infoExpanded.value;
}

// The overlay is sized by its content, which CSS cannot animate. Whenever the content changes
// (expanded or collapsed, or another object while the stream scrolls) it slides from the height
// it shows to the new one. The observer reports after layout and before paint, so the new height
// is never shown before the animation starts
let infoShown = null
let infoAnimation = null
useResizeObserver(infoContentRef, () => {
  const el = infoOverlayRef.value;
  if (!el)
    return;
  // A new overlay starts at its own height
  if (infoShown?.el !== el) {
    infoShown = { el, height: el.offsetHeight };
    return;
  }
  // Mid-slide, start from where it is now
  const from = infoAnimation ? el.getBoundingClientRect().height : infoShown.height;
  infoAnimation?.cancel();
  const to = el.offsetHeight;
  infoShown.height = to;
  if (Math.abs(from - to) < 1)
    return;
  // No scrollbar while the content is squeezed between the two heights
  const scroller = el.querySelector('.stream-info-scroll');
  scroller.style.overflowY = 'hidden';
  const animation = el.animate([{ height: `${from}px` }, { height: `${to}px` }],
    { duration: 500, easing: 'cubic-bezier(0.33, 1, 0.68, 1)' });
  infoAnimation = animation;
  animation.onfinish = animation.oncancel = () => {
    if (infoAnimation !== animation)
      return;
    infoAnimation = null;
    scroller.style.overflowY = '';
  };
})

// Some iOS browsers ignore overscroll-behavior on the page: a vertical move the overlay cannot
// take itself (nothing to scroll, or already at that end) is stopped before it bounces the page
let touchStartY = 0
const onOverlayTouchStart = (event) => {
  touchStartY = event.touches[0].clientY;
}
const onOverlayTouchMove = (event) => {
  if (!isStream.value || event.touches.length !== 1)
    return;
  const y = event.touches[0].clientY;
  const dy = y - touchStartY;
  touchStartY = y;
  const scroller = event.currentTarget.querySelector('.stream-info-scroll') ?? event.currentTarget;
  const atTop = scroller.scrollTop <= 0;
  const atBottom = scroller.scrollTop + scroller.clientHeight >= scroller.scrollHeight - 1;
  if ((dy > 0 && atTop) || (dy < 0 && atBottom))
    event.preventDefault();
}

// A click on the details closes them, but not the expand toggle
const onInfoClick = (event) => {
  if (event.target.closest('.stream-expand-toggle'))
    return;
  infoOpen.value = false;
}

const menuBtn = ref(null)

// The side strips under the corner buttons (from the screen edge to one button width past the button,
// from below the menu button down) toggle their overlay, and switch straight to it from the other one.
// A click anywhere else on the photos closes an open overlay
const onStreamClick = (event) => {
  // With nothing found the filters stay open, as they are the way to find something again
  if (filtersOpen.value && coinsList.value.length === 0)
    return;
  // The filters and info buttons are hidden while an overlay is open; they share the menu button's size and inset
  const menuRect = menuBtn.value.$el.getBoundingClientRect();
  const streamRect = event.currentTarget.getBoundingClientRect();
  const inStrips = event.clientY >= menuRect.bottom + menuRect.top;
  const stripWidth = menuRect.right - streamRect.left + menuRect.width;
  const onFilters = inStrips && event.clientX <= streamRect.left + stripWidth;
  const onInfo = inStrips && event.clientX >= streamRect.right - stripWidth;
  filtersOpen.value = onFilters && !filtersOpen.value;
  infoOpen.value = onInfo && !infoOpen.value;
}

const clear = async () => {
  coinId.value = null
  currentIndex.value = 0
  streamCount.value = STREAM_PAGE
  filtersOpen.value = false
  infoOpen.value = false
  gridOpen.value = false
  searchVal.value = null
  sortedBy.value = null
  reverseSort.value = false
  selectedStatus.value = null
  selectedCountry.value = null
  selectedYear.value = null
  selectedSeries.value = null
  selectedType.value = null
  selectedPeriod.value = null
  selectedMint.value = null
  coinsList.value = []
  collectionFilters.value = {}
  await clearImages()
}

const coinId = ref(null)

defineExpose({
  onOpenFile,
  clear,
  coinId
})

function generateDescription( coin_data ) {
  let desc = [];
  if (coin_data[3])
    desc.push(coin_data[3]);
  if (coin_data[4] || coin_data[5])
    desc.push(convertFraction(props.settings.convert_fraction, coin_data[4]) + ' ' + coin_data[5]);
  if (coin_data[9])
    desc.push(coin_data[9]);
  if (coin_data[6]) {
    desc.push(formatYear(props.settings.enable_bc, coin_data[6]));
  }
  if (coin_data[7])
    desc.push(coin_data[7]);
  if (coin_data[8])
    desc.push(coin_data[8]);

  return desc;
}

const loadCoins = () => service.loadCoins(
      searchVal.value,
      sortedBy.value,
      reverseSort.value,
      selectedStatus.value,
      selectedCountry.value,
      selectedYear.value,
      selectedSeries.value,
      selectedType.value,
      selectedPeriod.value,
      selectedMint.value
  );

const onChanged = async () => {
  coinsList.value = []

  savedFilters.value = {...savedFilters.value, [openedFile.value]: {
    status: selectedStatus.value,
    country: selectedCountry.value,
    year: selectedYear.value,
    series: selectedSeries.value,
    type: selectedType.value,
    period: selectedPeriod.value,
    mint: selectedMint.value,
  }};

  const ret = await loadCoins();
  if (ret) {
    coinsList.value = ret.coinsList;
    collectionFilters.value = ret.collectionFilters;
  }

  currentIndex.value = 0;
  streamCount.value = STREAM_PAGE;
  await scrollStreamTo(0);
}

const loadImage = async (coinId) => {
  if (coinId in images.value)
    return;

  const img = await service.loadImage(coinId, imagePresentation.value);
  if (img) {
    const blob = new Blob([img], { type: 'image/webp' });
    images.value[coinId] = URL.createObjectURL(blob);
  }
  else {
    images.value[coinId] = null;
  }
}

const onCoinClick = async (coin_id) => {
  if (props.layout === 'tablet')
    coinId.value = coin_id;
  else
    router.push('/coin/' + coin_id);
}
</script>

<template>
  <!-- In the stream layout the sort, filters and search float over the photos -->
  <Transition name="stream-slide-up" :css="!layoutSwitching">
  <div v-show="!isStream || filtersOpen" :class="{'stream-overlay stream-filters v-theme--dark': isStream}"
           @touchstart.passive="onOverlayTouchStart" @touchmove="onOverlayTouchMove">
  <!-- Over the stream the fields and their drop-down lists keep the dark theme, whatever the app's theme -->
  <v-theme-provider :theme="isStream ? 'dark' : undefined">
  <v-container>
    <SortItem :fields="fields" :settings="settings" :compact="isStream" @sort-by-changed="onChanged" v-model="sortedBy" v-model:reverse="reverseSort" />
  </v-container>

  <v-container>
    <FilterItem :filters="collectionFilters['status']" field="status" :settings="settings" @filter-changed="onChanged" v-model="selectedStatus" />
    <FilterItem :filters="collectionFilters['country']" field="country" :settings="settings" @filter-changed="onChanged" v-model="selectedCountry" />
    <FilterItem :filters="collectionFilters['year']" field="year" :settings="settings" @filter-changed="onChanged" v-model="selectedYear" />
    <FilterItem :filters="collectionFilters['series']" field="series" :settings="settings" @filter-changed="onChanged" v-model="selectedSeries" />
    <FilterItem :filters="collectionFilters['type']" field="type" :settings="settings" @filter-changed="onChanged" v-model="selectedType" />
    <FilterItem :filters="collectionFilters['period']" field="period" :settings="settings" @filter-changed="onChanged" v-model="selectedPeriod" />
    <FilterItem :filters="collectionFilters['mint']" field="mint" :settings="settings" @filter-changed="onChanged" v-model="selectedMint" />
  </v-container>

  <v-container v-if="coinsList.length > 0 || searchVal">
    <v-text-field
        v-model="searchVal"
        :label="i18n.global.t('Search')"
        @change="onChanged"
        @click:clear="onChanged"
        @keydown.enter="$event.target.blur()"
        clearable
        density="comfortable"
        hide-details
    />
  </v-container>
  </v-theme-provider>
  </div>
  </Transition>

  <template v-if="isStream">
    <div class="stream" ref="streamRef" :class="{'stream--dimmed': gridOpen && coinsList.length > 0}" @scroll.passive="onStreamScroll" @click="onStreamClick">
      <div v-for="coin in streamCoins" :key="coin[0]" class="stream-item">
        <template v-if="streamImage(coin[0])">
          <img v-for="src in streamImage(coin[0])" :key="src" :src="src" :alt="coin[1]" class="stream-image stream-fade-in" />
        </template>
        <div v-else-if="streamImage(coin[0]) === null" class="stream-card stream-fade-in text-center pa-6">
          <div class="text-headline-medium pb-2">{{ coin[1] }}</div>
          <div class="text-body-large stream-card-subtitle">{{ generateDescription(coin).join(', ') }}</div>
        </div>
        <v-progress-circular v-else indeterminate color="primary" class="stream-loading" />
      </div>
      <!-- Nothing matches the search or the filters -->
      <div v-if="settings.type && coinsList.length === 0" class="stream-empty text-body-large">
        {{ i18n.global.t('$vuetify.noDataText') }}
      </div>
    </div>

    <!-- Hidden when nothing is found too, so the stream's message shows through -->
    <div ref="gridRef" class="stream-grid" :class="{'stream-grid--hidden': !gridOpen || coinsList.length === 0}" @scroll.passive="onGridScroll">
      <div v-for="(coin, index) in streamCoins" :key="coin[0]" class="stream-grid-item" @click="onGridItemClick(index)">
        <img v-if="gridImage(coin[0])" :src="gridImage(coin[0])" :alt="coin[1]" class="stream-fade-in" />
        <div v-else-if="streamImage(coin[0]) === null" class="text-body-small pa-2">{{ coin[1] }}</div>
      </div>
    </div>

    <Transition name="stream-slide-up">
      <div v-if="infoOpen && currentCoinId" ref="infoOverlayRef" class="stream-overlay stream-info v-theme--dark" @click="onInfoClick"
           @touchstart.passive="onOverlayTouchStart" @touchmove="onOverlayTouchMove">
        <v-btn class="stream-expand-toggle" :class="{'stream-expand-toggle--open': infoExpanded}"
               variant="text" color="on-surface" size="small" icon="mdi-chevron-up" @click="toggleInfoExpanded" />
        <div class="stream-info-scroll">
          <div ref="infoContentRef">
            <CoinView :settings="settings" :coin_id="currentCoinId" layout="stream" :expanded="infoExpanded" />
          </div>
        </div>
      </div>
    </Transition>

    <v-btn ref="menuBtn" class="stream-btn stream-btn-menu" :class="{'stream-btn--hidden': !buttonsVisible}" icon="mdi-menu" variant="text" @click="emit('openMenu')" />
    <v-btn class="stream-btn stream-btn-grid" :class="{'stream-btn--hidden': !buttonsVisible}" :icon="gridOpen ? 'mdi-view-day' : 'mdi-view-grid-outline'" variant="text" @click="toggleGrid" />
    <!-- An open overlay hides these; a click outside it closes it -->
    <Transition name="stream-btn-fade">
      <v-btn v-if="!filtersOpen && !infoOpen" class="stream-btn stream-btn-filters" :class="{'stream-btn--hidden': !buttonsVisible}" icon="mdi-magnify" variant="text" @click="filtersOpen = true" />
    </Transition>
    <Transition name="stream-btn-fade">
      <v-btn v-if="!filtersOpen && !infoOpen && !gridOpen" class="stream-btn stream-btn-info" :class="{'stream-btn--hidden': !buttonsVisible}" icon="mdi-information-outline" variant="text" @click="infoOpen = true" />
    </Transition>
  </template>

  <v-container v-else class="pa-0 ma-0">
    <v-list lines="two">
      <v-list-item
        v-for="coin in coinsList"
        :key="coin[0]"
        :subtitle="generateDescription(coin).join(', ')"
        :title="coin[1]"
        @click="onCoinClick(coin[0])"
        class="pa-1"
      >
        <template v-slot:prepend v-if="imagePresentation === 'obverse'">
          <v-lazy :width="56">
            <v-img :src="images[coin[0]]" :width="56" max-height="56" :tmp="loadImage(coin[0])" />
          </v-lazy>
        </template>
        <template v-slot:prepend v-else-if="imagePresentation === 'reverse'">
          <v-lazy :width="56">
            <v-img :src="images[coin[0]]" :width="56" max-height="56" :tmp="loadImage(coin[0])" />
          </v-lazy>
        </template>
        <template v-slot:prepend v-else-if="imagePresentation === 'both'">
          <v-lazy :width="100">
            <v-img :src="images[coin[0]]" :width="100" max-height="56" :tmp="loadImage(coin[0])" />
          </v-lazy>
        </template>
        <template v-slot:prepend v-else>
          <v-img :src="images[coin[0]]" :width="100" max-height="56" />
        </template>
        <template v-slot:append>
          <StatusItem :status="coin[2]" :statuses="settings.statuses" :statusPresentation="statusPresentation" />
        </template>
      </v-list-item>
    </v-list>
  </v-container>
</template>

<style scoped>
:deep(.v-list-item__spacer) {
  width: 6px !important;
}

.stream {
  position: fixed;
  inset: 0;
  z-index: 1;
  overflow-y: auto;
  /* White in the light theme, black in the dark one */
  background: rgb(var(--v-theme-background));
  /* No scrollbar: it would eat into the right margin of the info overlay and buttons */
  scrollbar-width: none;
}
.stream::-webkit-scrollbar {
  display: none;
}
/* Darkens as the grid fades in over it, and is back at once when the grid goes */
.stream--dimmed {
  filter: brightness(0);
  transition: filter 0.6s ease-in-out;
}
/* Pure black instead of the dark theme's #121212 */
.v-theme--dark .stream {
  background: #000;
}
.stream-item {
  height: 100dvh;
  display: flex;
  align-items: center;
  justify-content: center;
}
.stream-image {
  /* Fill the screen height, side by side: smaller photos are scaled up, keeping their proportions */
  height: 100%;
  min-width: 0;
  max-width: 100%;
  object-fit: contain;
}
.stream-card {
  color: rgb(var(--v-theme-on-background));
  max-width: 600px;
}

/* Portrait: a feed of full-width photos one under another, each as tall as its photo */
@media (orientation: portrait) {
  .stream-item {
    height: auto;
    flex-direction: column;
    /* Room for a photo that is still loading, so the feed does not jump much when it arrives */
    min-height: 50vw;
    margin-bottom: 8px;
  }
  .stream-image {
    width: 100%;
    height: auto;
  }
}
.stream-card-subtitle {
  opacity: 0.7;
}

/* Photos and title cards fade in instead of popping up */
.stream-fade-in {
  animation: stream-fade-in 0.4s ease-out;
}
@keyframes stream-fade-in {
  from { opacity: 0; }
}
/* The spinner shows up only when loading takes noticeably long */
.stream-loading {
  opacity: 0;
  animation: stream-delayed-show 0.3s ease-out 0.6s forwards;
}
@keyframes stream-delayed-show {
  to { opacity: 1; }
}
/* In the upper half, clear of the filters; it shows up late like the spinner, so a reload of the list
   does not flash it */
.stream-empty {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 50dvh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  text-align: center;
  color: rgba(var(--v-theme-on-background), var(--v-medium-emphasis-opacity));
  opacity: 0;
  animation: stream-delayed-show 0.3s ease-out 0.6s forwards;
}

/* Thumbnails over the stream, each a whole coin in a square */
.stream-grid {
  position: fixed;
  inset: 0;
  z-index: 1;
  overflow-y: auto;
  scrollbar-width: none;
  background: rgb(var(--v-theme-background));
  display: grid;
  /* As many columns as squares of a quarter of the screen's shorter side fit, stretched to the full width:
     3 on a phone in portrait, more in landscape and on larger screens */
  --grid-cell: 25vmin;
  grid-template-columns: repeat(auto-fill, minmax(var(--grid-cell), 1fr));
  align-content: start;
  gap: 12px;
  padding: 12px;
  /* Switching fades in the view that comes and darkens the one that goes, at the same time */
  transition: opacity 0.6s ease-in-out, filter 0s, visibility 0s;
}
/* Photos are usually taken on black: in the dark theme the gaps match them instead of showing as a lattice */
.v-theme--dark .stream-grid {
  background: #000;
}
/* Faded out and out of reach, but still laid out, so it keeps its scroll position */
.stream-grid--hidden {
  opacity: 0;
  visibility: hidden;
  filter: brightness(0);
  transition: opacity 0.6s ease-in-out, filter 0.6s ease-in-out, visibility 0s 0.6s;
}
.stream-grid::-webkit-scrollbar {
  display: none;
}
/* With a mouse the screen is bigger and seen from further away: smaller squares, more of them */
@media (pointer: fine) {
  .stream-grid {
    --grid-cell: 18vmin;
  }
}
.stream-grid-item {
  position: relative;
  aspect-ratio: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  cursor: pointer;
}
/* Out of the flow, so a large photo cannot stretch its square: it is scaled down into it */
.stream-grid-item img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.stream-overlay {
  position: fixed;
  z-index: 2;
  /* Edge to edge along the bottom, with the home indicator area inside; the corner buttons float above the overlay */
  left: 0;
  right: 0;
  bottom: 0;
  padding-bottom: env(safe-area-inset-bottom);
  max-height: calc(100dvh - 80px);
  overflow-y: auto;
  /* A plain see-through tint, no blur, and a soft drop shadow; always in the dark theme's colors
     (the v-theme--dark class), whatever the app's theme */
  background: rgba(var(--v-theme-surface), 0.77);
  color: rgb(var(--v-theme-on-surface));
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.35);
}
/* Let the glass show through the fields and the details list */
.stream-overlay :deep(.v-field) {
  background: transparent;
}
/* base.css resets margin outside any CSS layer, which beats Vuetify's layered label indent */
.stream-overlay :deep(.v-field-label:not(.v-field-label--floating)) {
  margin-inline-start: var(--v-field-padding-start);
}
.stream-filters {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 16px;
  padding: 16px 16px calc(16px + env(safe-area-inset-bottom));
}
/* The sort, the filters and the search sit side by side in one grid: one column on a phone,
   two on a tablet, three on a wide screen */
.stream-filters > :deep(.v-container) {
  display: contents;
}
/* The grid gap spaces the fields, so they leave out their empty message line */
.stream-filters :deep(.v-input__details) {
  display: none;
}
@media (min-width: 600px) {
  .stream-filters {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@media (min-width: 960px) {
  .stream-filters {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
.stream-info {
  /* Sized by its content, at most half the screen; beyond that the details scroll */
  max-height: 50dvh;
  padding: 8px 8px calc(8px + env(safe-area-inset-bottom));
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
/* The title is one step smaller than in the details view (title-large instead of headline-small) */
.stream-info :deep(.text-headline-small) {
  font-size: 1.375rem;
  line-height: 1.27273;
}
.stream-info-scroll {
  min-height: 0;
  overflow-y: auto;
}
/* A thin, minimal scrollbar inside the overlays (standard properties, plus WebKit for Safari) */
.stream-overlay,
.stream-info-scroll {
  scrollbar-width: thin;
  scrollbar-color: rgba(var(--v-theme-on-surface), 0.3) transparent;
}
.stream-overlay::-webkit-scrollbar,
.stream-info-scroll::-webkit-scrollbar {
  width: 4px;
}
.stream-overlay::-webkit-scrollbar-track,
.stream-info-scroll::-webkit-scrollbar-track {
  background: transparent;
}
.stream-overlay::-webkit-scrollbar-thumb,
.stream-info-scroll::-webkit-scrollbar-thumb {
  background: rgba(var(--v-theme-on-surface), 0.3);
  border-radius: 2px;
}
/* The stream scrolls itself, so the page has nothing to scroll: a scroll over an overlay that fits
   would otherwise reach the page and bounce it, with its scrollbar (iOS, macOS trackpad) */
:global(html:has(.stream)) {
  overscroll-behavior: none;
}
/* The overlay's own padding is the bottom margin; the info button may overlap the last line.
   Only the long texts add a gap above them, so an object without them looks the same either way */
.stream-info-scroll :deep(.v-container:nth-last-child(2)) {
  padding-bottom: 0;
}
.stream-info-scroll :deep(.v-container:last-child) {
  padding-top: 0;
  padding-bottom: 0;
}
.stream-info-scroll :deep(.v-container:last-child > :first-child) {
  margin-top: 16px;
}
/* The long texts read as paragraphs across the whole overlay, without the container's breakpoint width */
.stream-info-scroll :deep(.v-container:last-child) {
  max-width: none;
}
.stream-info-scroll :deep(.v-container:last-child p) {
  text-align: justify;
}
/* Points up to expand the details and turns over to point down while they are expanded */
.stream-expand-toggle :deep(.v-icon) {
  transition: transform 0.5s cubic-bezier(0.33, 1, 0.68, 1);
}
.stream-expand-toggle--open :deep(.v-icon) {
  transform: rotate(180deg);
}
/* The expand toggle sits in the top right corner; the title wraps before it */
.stream-expand-toggle {
  position: absolute;
  top: 8px;
  right: 8px;
  z-index: 1;
}
/* The fields and long texts keep the title's small inset, as the overlay has its own padding */
.stream-info-scroll :deep(.v-container:not(:first-child)) {
  padding-left: 4px;
  padding-right: 4px;
}
.stream-info-scroll :deep(.v-container:first-child) {
  padding-right: 40px;
}
/* The fields are label and value pairs in one grid, without the details view's own rows and columns,
   so each label stays beside its value even on narrow screens, where the details view stacks them */
.stream-info :deep(dl) {
  display: grid;
  grid-template-columns: minmax(0, 35fr) minmax(0, 65fr);
  column-gap: 8px;
}
.stream-info :deep(dl > .v-row),
.stream-info :deep(dl > .v-row > .v-col),
.stream-info :deep(dl > .v-row > .v-col > .v-row) {
  display: contents;
}
.stream-info :deep(dl .v-col) {
  max-width: none;
}
/* A landscape overlay wide enough for it puts two pairs side by side */
@media (orientation: landscape) and (min-width: 700px) {
  .stream-info :deep(dl) {
    grid-template-columns: repeat(2, minmax(0, 35fr) minmax(0, 65fr));
  }
  .stream-info :deep(dl dd.v-col) {
    padding-right: 16px;
  }
}

.stream-btn {
  position: fixed;
  z-index: 3;
  /* Liquid glass; the shadow keeps it visible on a background of the same color */
  color: rgb(var(--v-theme-on-surface));
  background: rgba(var(--v-theme-surface), 0.28);
  /* The minifier keeps only the last of the two, so the standard property must come last */
  -webkit-backdrop-filter: blur(24px) saturate(180%);
  backdrop-filter: blur(24px) saturate(180%);
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.3);
  /* A slow, soft fade both when they hide after a while and when an overlay opens or closes */
  transition: opacity 1s cubic-bezier(0.65, 0, 0.35, 1);
}
.stream-btn--hidden,
.stream-btn-fade-enter-from,
.stream-btn-fade-leave-to {
  opacity: 0;
}
/* A button on its way out no longer takes clicks */
.stream-btn-fade-leave-active {
  pointer-events: none;
}

/* The filters and the details slide in from the bottom, and slide back down more slowly,
   easing in and out (cubic) */
.stream-slide-up-enter-active {
  transition: transform 0.35s cubic-bezier(0.2, 0.8, 0.2, 1), opacity 0.35s;
}
.stream-slide-up-leave-active {
  transition: transform 0.6s cubic-bezier(0.65, 0, 0.35, 1), opacity 0.6s cubic-bezier(0.65, 0, 0.35, 1);
}
.stream-slide-up-enter-from,
.stream-slide-up-leave-to {
  transform: translateY(calc(100% + 24px));
  opacity: 0;
}
.stream-btn-menu {
  top: calc(16px + env(safe-area-inset-top));
  left: 16px;
}
.stream-btn-filters {
  bottom: calc(16px + env(safe-area-inset-bottom));
  left: 16px;
}
.stream-btn-grid {
  top: calc(16px + env(safe-area-inset-top));
  right: 16px;
}
.stream-btn-info {
  bottom: calc(16px + env(safe-area-inset-bottom));
  right: 16px;
}
</style>
