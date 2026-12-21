import { ref } from "vue";
import { useLocalStorage } from "@vueuse/core";

export const imagePresentation = useLocalStorage('image-presentation', 'image')
export const statusPresentation = useLocalStorage('status-presentation', 'text_icon')
export const currentTheme = useLocalStorage('theme', 'light')
export const currentLayout = useLocalStorage('layout', 'phone')
export const apiKey = useLocalStorage('apiKey', null )
export const serverUrl = useLocalStorage('serverUrl', null )
// The last opened server file, opened again on start
export const lastRemoteFile = useLocalStorage('last-remote-file', null)
// The name of the open file: its own settings are saved under it
export const openedFile = ref(null)
// The selected filters, by file name
export const savedFilters = useLocalStorage('filters', {})
