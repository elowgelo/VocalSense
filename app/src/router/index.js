import { ref } from 'vue';
import { createRouter, createWebHistory } from 'vue-router';
import { api, getStoredUser, setStoredUser, isAdminUser } from '../api/client';
import HomeView from '../views/HomeView.vue';
import TunerView from '../views/TunerView.vue';
import RangeFinderView from '../views/RangeFinderView.vue';
import StudioView from '../views/StudioView.vue';
import ReportView from '../views/ReportView.vue';
import AnalyticsView from '../views/AnalyticsView.vue';
import CurriculumView from '../views/CurriculumView.vue';
import VocalRangeView from '../views/VocalRangeView.vue';
import ComparisonView from '../views/ComparisonView.vue';
import ProfileView from '../views/ProfileView.vue';
import SettingsView from '../views/SettingsView.vue';
import BillingView from '../views/BillingView.vue';
import LoginView from '../views/LoginView.vue';
import RegisterView from '../views/RegisterView.vue';
import OnboardingView from '../views/OnboardingView.vue';
import AdminView from '../views/AdminView.vue';
import LegalView from '../views/LegalView.vue';

// -------------------------------------------------------------
// Global Route Progress State (Top Loading Bar)
// -------------------------------------------------------------
export const isRouteLoading = ref(false);
export const routeProgress = ref(0);

let progressTimer = null;

export function startRouteLoading() {
  isRouteLoading.value = true;
  routeProgress.value = 18;
  clearInterval(progressTimer);
  progressTimer = setInterval(() => {
    if (routeProgress.value < 82) {
      const remaining = 82 - routeProgress.value;
      const step = Math.max(1, remaining * 0.18);
      routeProgress.value = Math.min(82, Number((routeProgress.value + step).toFixed(1)));
    }
  }, 100);
}

export function finishRouteLoading() {
  clearInterval(progressTimer);
  routeProgress.value = 100;
  setTimeout(() => {
    isRouteLoading.value = false;
    setTimeout(() => {
      if (!isRouteLoading.value) {
        routeProgress.value = 0;
      }
    }, 200);
  }, 220);
}

const routes = [
  { path: '/', name: 'home', component: HomeView, meta: { title: 'Beranda' } },
  { path: '/studio', name: 'studio', component: StudioView, meta: { title: 'Studio Vokal' } },
  { path: '/report', name: 'report', component: ReportView, meta: { title: 'Rapor Analisis Vokal', requiresAuth: true } },
  { path: '/tuner', name: 'tuner', component: TunerView, meta: { title: 'Chromatic Tuner' } },
  { path: '/range-finder', name: 'range-finder', component: RangeFinderView, meta: { title: 'Uji Jangkauan Vokal' } },
  { path: '/analytics', name: 'analytics', component: AnalyticsView, meta: { title: 'Analitik dan Arsip Vokal', requiresAuth: true } },
  { path: '/vocal-range', name: 'vocal-range', component: VocalRangeView, meta: { title: 'Peta Register Vokal dan Analisis', requiresAuth: true } },
  { path: '/comparison', name: 'comparison', component: ComparisonView, meta: { title: 'Komparasi Audio Vokal Side-by-Side', requiresAuth: true } },
  { path: '/curriculum', name: 'curriculum', component: CurriculumView, meta: { title: 'Kurikulum AI dan Tugas Latihan', requiresAuth: true } },
  { path: '/profile', name: 'profile', component: ProfileView, meta: { title: 'Profil Vokalis', requiresAuth: true } },
  { path: '/p/:handle', name: 'public-profile', component: ProfileView, meta: { title: 'Profil Publik Vokalis' } },
  { path: '/settings', name: 'settings', component: SettingsView, meta: { title: 'Pengaturan Studio', requiresAuth: true } },
  { path: '/billing', name: 'billing', component: BillingView, meta: { title: 'Profil dan Tagihan Langganan', requiresAuth: true } },
  { path: '/admin', name: 'admin', component: AdminView, meta: { title: 'Panel Administrator', requiresAuth: true, requiresAdmin: true } },
  { path: '/login', name: 'login', component: LoginView, meta: { title: 'Masuk Akun' } },
  { path: '/register', name: 'register', component: RegisterView, meta: { title: 'Daftar Akun' } },
  { path: '/onboarding', name: 'onboarding', component: OnboardingView, meta: { title: 'Kalibrasi Onboarding', requiresAuth: true } },
  { path: '/terms', name: 'terms', component: LegalView, meta: { title: 'Syarat dan Ketentuan' } },
  { path: '/privacy', name: 'privacy', component: LegalView, meta: { title: 'Kebijakan Privasi' } },
  { path: '/refund', name: 'refund', component: LegalView, meta: { title: 'Kebijakan Pengembalian Dana' } },
  { path: '/:pathMatch(.*)*', redirect: '/' }
];

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 };
  }
});

router.beforeEach(async (to, from, next) => {
  startRouteLoading();
  document.title = `${to.meta.title || 'Studio'} — VocalSense AI`;
  const token = localStorage.getItem('vs_token');
  if (to.meta.requiresAuth && !token) {
    return next({ path: '/login', query: { redirect: to.fullPath } });
  }
  if (to.meta.requiresAdmin) {
    let user = getStoredUser();
    if (!isAdminUser(user) && token) {
      try {
        const res = await api.getMe();
        user = res?.user || res;
        if (user?.id) setStoredUser(user);
      } catch {
        user = null;
      }
    }
    if (!isAdminUser(user)) {
      return next({ path: '/studio' });
    }
  }
  next();
});

router.afterEach(() => {
  finishRouteLoading();
});

router.onError(() => {
  finishRouteLoading();
});

export default router;