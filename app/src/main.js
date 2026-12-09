import { createApp } from 'vue';
import App from './App.vue';
import router from './router';

// Local Bundled Fonts (Single source of truth, bypasses adblockers)
import '@fontsource/poppins/400.css';
import '@fontsource/poppins/500.css';
import '@fontsource/poppins/600.css';
import '@fontsource/poppins/700.css';
import '@fontsource/jetbrains-mono/400.css';
import '@fontsource/jetbrains-mono/500.css';
import '@fontsource/jetbrains-mono/600.css';
import '@fontsource-variable/material-symbols-rounded/full.css';

import './assets/studio-pro.css';

const app = createApp(App);
app.use(router);
app.mount('#app');
