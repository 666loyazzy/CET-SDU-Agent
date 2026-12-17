import { createApp } from 'vue';
import { createPinia } from 'pinia';
import ElementPlus from 'element-plus';
import App from './App.vue';
import router from './router';
import 'element-plus/dist/index.css'
import './assets/navigation.css';
import './assets/main.css';
import './assets/prose.css';
import './assets/appearance.css';
import './assets/porcelain.css';
import './assets/campus.css';
import './assets/rhine/system.css';
import './assets/rhine/navigation.css';
import './assets/rhine/study.css';
import './assets/rhine/instruments.css';
import './assets/rhine/atlas.css';
// import axios from 'axios';


const app = createApp(App)

app.use(ElementPlus)
app.use(createPinia())
app.use(router)
/* 注意：如果你的项目中有使用axios，请用下面一行代码将全局axios复位为你的axios！！ */
// window.axios = axios
app.mount('#app')

// if ('serviceWorker' in navigator) {
//   window.addEventListener('load', () => {
//     navigator.serviceWorker.register('/service-worker.js').then(registration => {
//       console.log('Service Worker registered with scope: ', registration.scope);
//     }).catch(error => {
//       console.log('Service Worker registration failed: ', error);
//     });
//   });
// }
