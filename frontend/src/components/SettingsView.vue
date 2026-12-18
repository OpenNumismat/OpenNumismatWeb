<script setup>
import {computed, onMounted, onUnmounted, ref, watch} from "vue";
import { useTheme } from 'vuetify'
import { languageList, setLocale } from '@/i18n'
import i18n from '@/i18n'
import {appTitle} from "@/composables/appTitle.js"
import {imagePresentation, statusPresentation, currentTheme, currentLayout, apiKey, serverUrl, openedFile} from "@/composables/useSettings";
import {useService} from "@/composables/useService.js";
import {coinFields, currentFields, savedFields, sortByBasic} from "@/composables/useFields.js";

const props = defineProps({
  // The open collection's settings: the names of its fields
  settings: Object,
})

const localServerUrl = ref('');
const localApiKey = ref('');

const isServerLess = import.meta.env.VITE_SERVERLESS;
const isNativeApp = import.meta.env.VITE_PLATFORM_ANDROID;

const infoMessage = ref(null);
const hasInfoMessage = computed({
  get: () => !!infoMessage.value,
  set: (value) => {
    if (!value) infoMessage.value = null;
  }
});
const clearInfoMessage = async () => {
  infoMessage.value = null;
}

const languageItems = Object.entries(languageList).map(([key, value]) => ({
  lang: key,
  name: value
}))

const statusItems = [
  {value: 'text', title: 'status_view_text'},
  {value: 'icon', title: 'status_view_icon'},
  {value: 'icon_text', title: 'status_view_icon_text'},
  {value: 'text_icon', title: 'status_view_text_icon'},
]

const imageViewItems = [
  {value: 'image', title: 'image_view_image'},
  {value: 'obverse', title: 'image_view_obverse'},
  {value: 'reverse', title: 'image_view_reverse'},
  {value: 'both', title: 'image_view_both'},
]

const appTheme = useTheme()

// The fields of the open file, saved on every change. A new row has no field until one is chosen
const fields = ref(currentFields.value.map(item => ({...item})))
watch(fields, () => {
  savedFields.value = {...savedFields.value, [openedFile.value]: fields.value.filter(item => item.field)}
}, {deep: true})

// A row offers its own field and the ones no other row has
const fieldItems = (own) => Object.keys(coinFields)
  .filter(field => field === own || !fields.value.some(item => item.field === field))
  .map(field => ({value: field, title: coinFields[field].title(props.settings)}))
const canAddField = computed(() => fields.value.length < Object.keys(coinFields).length)
// Only one new row at a time: the next one comes once it has a field
const hasEmptyField = computed(() => fields.value.some(item => !item.field))
const addField = () => fields.value.push({field: null, basic: false})
// The basic fields stay at the top: a field marked basic goes up, unmarked it goes down
const setBasic = (index, basic) => {
  fields.value[index].basic = basic
  fields.value = sortByBasic(fields.value)
}
const removeField = (index) => fields.value.splice(index, 1)

// The rows move like a playlist: a row dragged by its handle takes the place of the row under the pointer
const rowsRef = ref(null)
let dragIndex = null
const startDrag = (index, event) => {
  dragIndex = index
  event.currentTarget.setPointerCapture(event.pointerId)
}
const drag = (event) => {
  if (dragIndex === null)
    return
  const rows = [...rowsRef.value.children]
  let target = rows.findIndex(row => event.clientY < row.getBoundingClientRect().bottom)
  if (target === -1)
    target = rows.length - 1
  if (target !== dragIndex) {
    fields.value.splice(target, 0, ...fields.value.splice(dragIndex, 1))
    dragIndex = target
  }
}
// A row dragged out of its group, basic or not, goes back to it
const endDrag = () => {
  if (dragIndex !== null)
    fields.value = sortByBasic(fields.value)
  dragIndex = null
}

onMounted(async () => {
  appTitle.pushTitle(i18n.global.t('title_settings'))

  localServerUrl.value = serverUrl.value
  localApiKey.value = apiKey.value
})
onUnmounted(async () => {
  serverUrl.value = localServerUrl.value
  apiKey.value = localApiKey.value

  appTitle.popTitle()
})

const handleThemeChange = (theme) => {
  appTheme.change(theme)
}

const isChecking = ref(false);

const checkServer = async () => {
  isChecking.value = true

  let result = false;
  const service = useService();
  if (isNativeApp)
    result = await service.checkServerConfig(localApiKey.value, localServerUrl.value);
  else
    result = await service.checkServerConfig(localApiKey.value);

  if (result)
    infoMessage.value = i18n.global.t('Server available')

  isChecking.value = false
}
</script>

<template>
  <v-list>
    <v-list-subheader>
      {{ i18n.global.t('Interface') }}
    </v-list-subheader>
    <v-divider />
    <v-list-item :title="i18n.global.t('settings_theme')">
      <template v-slot:append>
        <v-list-item-action>
          <v-btn-toggle
              v-model="currentTheme"
              rounded="xl"
              border
              @update:model-value="handleThemeChange"
          >
            <v-btn value="dark" icon="mdi-weather-night"></v-btn>
            <v-btn value="system" icon="mdi-brightness-auto"></v-btn>
            <v-btn value="light" icon="mdi-weather-sunny"></v-btn>
          </v-btn-toggle>
        </v-list-item-action>
      </template>
    </v-list-item>
    <v-list-item :title="i18n.global.t('settings_layout')">
      <template v-slot:append>
        <v-list-item-action>
          <v-btn-toggle
              v-model="currentLayout"
              rounded="xl"
              border
          >
            <v-btn value="phone" icon="mdi-cellphone"></v-btn>
            <v-btn value="tablet" icon="mdi-tablet"></v-btn>
            <v-btn value="stream" icon="mdi-view-day"></v-btn>
          </v-btn-toggle>
        </v-list-item-action>
      </template>
    </v-list-item>
    <v-list-item :title="i18n.global.t('settings_language')">
      <template v-slot:append>
        <v-list-item-action>
          <v-select
              v-model="$i18n.locale"
              :items="languageItems"
              item-title="name"
              item-value="lang"
              @update:model-value="setLocale"
              density="comfortable"
              hide-details
          >
          </v-select>
        </v-list-item-action>
      </template>
    </v-list-item>
    <v-list-item :title="i18n.global.t('settings_status')">
      <template v-slot:append>
        <v-list-item-action>
          <v-select
              v-model="statusPresentation"
              :items="statusItems"
              :item-title="item => i18n.global.t(item.title)"
              density="comfortable"
              hide-details
          >
          </v-select>
        </v-list-item-action>
      </template>
    </v-list-item>
    <v-list-item :title="i18n.global.t('settings_image_view')">
      <template v-slot:append>
        <v-list-item-action>
          <v-select
              v-model="imagePresentation"
              :items="imageViewItems"
              :item-title="item => i18n.global.t(item.title)"
              density="comfortable"
              hide-details
          >
          </v-select>
        </v-list-item-action>
      </template>
    </v-list-item>
    <!-- The fields of the details, for the open file; collapsed on entry -->
    <v-list-group v-if="openedFile">
      <template v-slot:activator="{ props: activator }">
        <v-list-item v-bind="activator" :title="i18n.global.t('settings_fields')" :subtitle="openedFile" />
      </template>
      <div ref="rowsRef">
        <!-- The handle and the buttons take no room of their own: the gaps match the outer margin -->
        <div v-for="(item, index) in fields" :key="item.field ?? index" class="d-flex align-center ga-4 px-4 py-1">
          <v-icon
              icon="mdi-drag"
              color="grey"
              class="drag-handle"
              @pointerdown="startDrag(index, $event)"
              @pointermove="drag"
              @pointerup="endDrag"
              @pointercancel="endDrag"
          />
          <v-select
              v-model="item.field"
              :items="fieldItems(item.field)"
              density="comfortable"
              hide-details
          />
          <!-- Starred: a basic field -->
          <v-btn
              :icon="item.basic ? 'mdi-star' : 'mdi-star-outline'"
              :color="item.basic ? 'primary' : 'grey'"
              variant="text"
              width="24"
              height="24"
              @click="setBasic(index, !item.basic)"
          />
          <v-btn icon="mdi-delete" color="grey" variant="text" width="24" height="24" @click="removeField(index)" />
        </div>
      </div>
      <!-- 16px above the plus, like the gaps between the icons: the last row adds 4 of them -->
      <div v-if="canAddField" class="d-flex align-center ga-4 px-4 pt-3 pb-1">
        <v-icon icon="mdi-drag" class="invisible" />
        <v-btn icon="mdi-plus" variant="text" width="24" height="24" :disabled="hasEmptyField" @click="addField" />
      </div>
    </v-list-group>

    <template  v-if="!isServerLess">
      <v-list-subheader>
        {{ i18n.global.t('Server') }}
      </v-list-subheader>
      <v-divider />
      <template  v-if="isNativeApp">
        <v-list-item>
          <v-list-item-action>
            <v-text-field
                :label="i18n.global.t('Server URL')"
                v-model="localServerUrl"
                density="comfortable"
                hide-details
            />
          </v-list-item-action>
        </v-list-item>
      </template>
      <v-list-item>
        <v-list-item-action>
          <v-text-field
                :label="i18n.global.t('API Key')"
                v-model="localApiKey"
                density="comfortable"
                hide-details
          />
        </v-list-item-action>
      </v-list-item>
      <v-list-item>
        <v-list-item-action>
          <v-btn
            color="primary"
            variant="flat"
            :loading="isChecking"
            @click="checkServer"
          >
            {{ i18n.global.t('Check server settings') }}
          </v-btn>
        </v-list-item-action>
      </v-list-item>
    </template>
  </v-list>

  <v-snackbar v-model="hasInfoMessage" :timeout="5000" color="success" variant="tonal">
    <div class="text-subtitle-1 pb-2">{{ infoMessage }}</div>

    <template v-slot:actions>
      <v-btn
        icon="mdi-close"
        variant="text"
        @click="clearInfoMessage()"
      ></v-btn>
    </template>
  </v-snackbar>
</template>

<style scoped>
.drag-handle {
  cursor: grab;
  touch-action: none;
}
.invisible {
  visibility: hidden;
}
</style>
