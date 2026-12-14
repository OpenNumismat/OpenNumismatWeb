<script setup>
import i18n from "@/i18n";

// compact: one plain icon button that flips the direction, without background or accent color,
// for use over the stream layout's overlay
const props = defineProps(['fields', 'settings', 'compact'])
const emit = defineEmits(['sortByChanged'])
const sortedBy = defineModel()
const isReverse = defineModel('reverse')

const onChanged = async (val) => {
  emit('sortByChanged', val)
}

const flipDirection = () => {
  isReverse.value = !isReverse.value
  onChanged(isReverse.value)
}
</script>

<template>
  <v-row align="center" density="compact" v-if="fields.length > 0 && settings.type">
    <v-col class="mr-4">
      <v-select
        v-model="sortedBy"
        :items="fields"
        :label="i18n.global.t('Sort by')"
        :item-title="item => settings.fields[item]"
        @update:modelValue="onChanged"
        return-object
        clearable
        density="comfortable"
        inputmode="none"
        hide-details
      ></v-select>
    </v-col>

    <v-col cols="auto">
      <v-btn v-if="compact" variant="text" color="on-surface"
             :icon="isReverse ? 'mdi-sort-descending' : 'mdi-sort-ascending'" @click="flipDirection" />
      <v-btn-toggle v-else v-model="isReverse" @update:modelValue="onChanged" mandatory>
        <v-btn :value="false" icon="mdi-sort-ascending"></v-btn>
        <v-btn :value="true" icon="mdi-sort-descending"></v-btn>
      </v-btn-toggle>
    </v-col>
  </v-row>
</template>

<style scoped>

</style>
