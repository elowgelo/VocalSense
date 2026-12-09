<script setup>
import { ref, reactive, computed } from 'vue';
import { useRouter } from 'vue-router';
import Navbar from '../components/Navbar.vue';
import { api } from '../api/client';
import { loginWithGoogle } from '../utils/googleAuth';

const router = useRouter();

// Form Fields
const form = reactive({
  name: '',
  email: '',
  password: '',
  agreeTos: true,
});

// UI & Interaction States
const showPassword = ref(false);
const isLoading = ref(false);

// Validation & Error States (FigCraft 5-state depth)
const errors = reactive({
  name: '',
  email: '',
  password: '',
  tos: '',
  globalTitle: '',
  globalMessage: '',
});

// Password Strength Evaluation
const strengthScore = computed(() => {
  const p = form.password;
  if (!p) return 0;
  let score = 1;
  if (p.length >= 8) score++;
  if (/[A-Z]/.test(p) && /[0-9]/.test(p)) score++;
  if (/[^A-Za-z0-9]/.test(p) || p.length >= 12) score++;
  return score;
});

const strengthLabel = computed(() => {
  switch (strengthScore.value) {
    case 1: return 'Kekuatan: Lemah';
    case 2: return 'Kekuatan: Cukup';
    case 3: return 'Kekuatan: Baik';
    case 4: return 'Kekuatan: Sangat Kuat';
    default: return 'Kekuatan Kata Sandi';
  }
});

const strengthColor = computed(() => {
  switch (strengthScore.value) {
    case 1: return '#EF4444';
    case 2: return '#F59E0B';
    case 3: return '#22C55E';
    case 4: return '#D5FF40';
    default: return '#282824';
  }
});

function validateName(val) {
  if (!val || !val.trim()) {
    return 'Nama lengkap wajib diisi.';
  }
  if (val.trim().length < 2) {
    return 'Nama minimal 2 karakter.';
  }
  return '';
}

function validateEmail(val) {
  if (!val || !val.trim()) {
    return 'Alamat email wajib diisi.';
  }
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  if (!emailRegex.test(val.trim())) {
    return 'Format alamat email tidak valid.';
  }
  return '';
}

function validatePassword(val) {
  if (!val) {
    return 'Kata sandi wajib diisi.';
  }
  if (val.length < 8) {
    return 'Kata sandi minimal 8 karakter.';
  }
  return '';
}

function clearGlobalError() {
  errors.globalTitle = '';
  errors.globalMessage = '';
}

async function handleRegister() {
  clearGlobalError();

  // Validate form fields
  errors.name = validateName(form.name);
  errors.email = validateEmail(form.email);
  errors.password = validatePassword(form.password);
  errors.tos = form.agreeTos ? '' : 'Anda wajib menyetujui Ketentuan Layanan.';

  if (errors.name || errors.email || errors.password || errors.tos) {
    return;
  }

  isLoading.value = true;

  try {
    // 1. Register user
    await api.register(form.name.trim(), form.email.trim(), form.password, 'free');

    // 2. Automatically log the user in to acquire valid JWT session token
    await api.login(form.email.trim(), form.password);

    // 3. Notify app components (e.g. Navbar)
    window.dispatchEvent(new Event('auth-change'));
    window.dispatchEvent(new Event('storage'));

    // 4. Redirect seamlessly to Onboarding calibration wizard
    router.push('/onboarding');
  } catch (err) {
    console.error('Registration error:', err);

    // Map to FigCraft Screen_Auth_02_Register_Error alert banner
    errors.globalTitle = 'Pendaftaran Gagal';
    if (err.status === 400 || (err.message && err.message.includes('sudah terdaftar'))) {
      errors.globalMessage = 'Email ini sudah terdaftar dalam sistem. Silakan masuk atau gunakan email lain.';
    } else if (err.status === 422) {
      errors.globalMessage = 'Format data pendaftaran tidak valid. Periksa kembali form di bawah.';
    } else {
      errors.globalMessage = err.message || 'Gagal terhubung ke backend server. Periksa koneksi Anda.';
    }
  } finally {
    isLoading.value = false;
  }
}

async function handleGoogleSSO() {
  clearGlobalError();
  isLoading.value = true;
  try {
    await loginWithGoogle();
    router.push('/onboarding');
  } catch (err) {
    console.error('Google SSO error:', err);
    if (err && err.message) {
      errors.globalTitle = 'Google SSO Gagal';
      errors.globalMessage = err.message;
    }
  } finally {
    isLoading.value = false;
  }
}
</script>

<template>
  <div class="min-h-screen bg-[#0F0F0F] text-white font-['Poppins'] flex flex-col justify-between selection:bg-[#D5FF40] selection:text-[#0F0F0F] antialiased">
    <!-- Canonical Top Navbar -->
    <Navbar />

    <!-- Main Content Area: Centered Chassis Container -->
    <main class="flex-1 flex items-center justify-center p-4 sm:p-6 lg:p-8">
      
      <!-- [8589942068] Auth_Register_Chassis (440px, fill:#191917, border:white/[0.08], r:16) -->
      <section
        aria-labelledby="register-heading"
        class="w-full max-w-[440px] rounded-[16px] bg-[#191917] border border-white/[0.08] shadow-[0_24px_48px_rgba(0,0,0,0.6)] p-7 sm:p-9 sm:py-10 flex flex-col gap-[16px] transition-colors duration-200"
      >
        <!-- [8589942303] hdr_group -->
        <div class="flex flex-col gap-1 text-left">
          <h1 id="register-heading" class="text-[22px] leading-tight font-bold text-white tracking-tight">
            Buat Akun
          </h1>
          <p class="text-[12px] leading-relaxed text-[#C0C2B8]">
            Mulai kalibrasi vokal dan evaluasi bio-akustik presisi.
          </p>
        </div>

        <!-- [8589942397] alert_banner (FigCraft Screen_Auth_02_Register_Error) -->
        <div
          v-if="errors.globalTitle"
          role="alert"
          class="rounded-[8px] bg-[#221212] border border-[#EF4444]/30 p-3.5 flex items-start gap-3 transition-colors animate-in fade-in slide-in-from-top-1"
        >
          <span class="material-symbols-rounded text-[#EF4444] text-[18px] shrink-0 mt-0.5 select-none" aria-hidden="true">error</span>
          <div class="flex flex-col gap-0.5 text-left">
            <span class="text-[12.5px] font-semibold text-[#EF4444] leading-tight">
              {{ errors.globalTitle }}
            </span>
            <span class="text-[11.5px] leading-[17px] text-[#FCA5A5]">
              {{ errors.globalMessage }}
            </span>
          </div>
        </div>

        <!-- Register Form -->
        <form @submit.prevent="handleRegister" novalidate class="flex flex-col gap-[14px]">
          
          <!-- [8589942311] group_name -->
          <div class="flex flex-col gap-1.5 text-left">
            <div class="flex items-center justify-between">
              <label for="reg-name" class="text-[12px] font-medium text-[#C0C2B8]">
                Nama Lengkap
              </label>
              <span v-if="errors.name" class="text-[11px] text-[#EF4444] font-normal">
                {{ errors.name }}
              </span>
            </div>
            <div
              class="h-11 rounded-[8px] bg-[#131313] border px-3.5 flex items-center transition-colors"
              :class="errors.name ? 'border-[#EF4444] focus-within:ring-1 focus-within:ring-[#EF4444]/30' : 'border-white/[0.08] focus-within:border-[#D5FF40] focus-within:ring-1 focus-within:ring-[#D5FF40]/30'"
            >
              <input
                id="reg-name"
                v-model="form.name"
                type="text"
                autocomplete="name"
                required
                placeholder="Masukkan nama lengkap"
                :aria-invalid="!!errors.name"
                class="w-full bg-transparent text-[14px] text-white placeholder:text-[#6E7179] outline-none font-sans font-normal"
                @input="errors.name = ''"
              />
            </div>
          </div>

          <!-- [8589942315] group_email -->
          <div class="flex flex-col gap-1.5 text-left">
            <div class="flex items-center justify-between">
              <label for="reg-email" class="text-[12px] font-medium text-[#C0C2B8]">
                Alamat Email Resmi
              </label>
              <span v-if="errors.email" class="text-[11px] text-[#EF4444] font-normal">
                {{ errors.email }}
              </span>
            </div>
            <div
              class="h-11 rounded-[8px] bg-[#131313] border px-3.5 flex items-center transition-colors"
              :class="errors.email ? 'border-[#EF4444] focus-within:ring-1 focus-within:ring-[#EF4444]/30' : 'border-white/[0.08] focus-within:border-[#D5FF40] focus-within:ring-1 focus-within:ring-[#D5FF40]/30'"
            >
              <input
                id="reg-email"
                v-model="form.email"
                type="email"
                autocomplete="email"
                required
                placeholder="nama@email.com"
                :aria-invalid="!!errors.email"
                class="w-full bg-transparent text-[14px] text-white placeholder:text-[#6E7179] outline-none font-sans font-normal"
                @input="errors.email = ''"
              />
            </div>
          </div>

          <!-- [8589942319] group_pass -->
          <div class="flex flex-col gap-1.5 text-left">
            <div class="flex items-center justify-between">
              <label for="reg-password" class="text-[12px] font-medium text-[#C0C2B8]">
                Kata Sandi
              </label>
              <span v-if="errors.password" class="text-[11px] text-[#EF4444] font-normal">
                {{ errors.password }}
              </span>
            </div>
            <div
              class="h-11 rounded-[8px] bg-[#131313] border px-3.5 flex items-center justify-between gap-2 transition-colors"
              :class="errors.password ? 'border-[#EF4444] focus-within:ring-1 focus-within:ring-[#EF4444]/30' : 'border-white/[0.08] focus-within:border-[#D5FF40] focus-within:ring-1 focus-within:ring-[#D5FF40]/30'"
            >
              <input
                id="reg-password"
                v-model="form.password"
                :type="showPassword ? 'text' : 'password'"
                autocomplete="new-password"
                required
                placeholder="Minimal 8 karakter"
                :aria-invalid="!!errors.password"
                class="w-full bg-transparent text-[14px] text-white placeholder:text-[#6E7179] outline-none font-sans font-normal tracking-wide"
                @input="errors.password = ''"
              />
              <!-- Password Toggle Button -->
              <button
                type="button"
                @click="showPassword = !showPassword"
                class="text-[#8E8E93] hover:text-white transition-colors p-1 -mr-1 focus:outline-none focus-visible:text-[#D5FF40]"
                :aria-label="showPassword ? 'Sembunyikan kata sandi' : 'Tampilkan kata sandi'"
              >
                <span v-if="!showPassword" class="material-symbols-rounded text-[18px] select-none">visibility</span>
                <span v-else class="material-symbols-rounded text-[18px] select-none">visibility_off</span>
              </button>
            </div>
          </div>

          <!-- [8589942324] group_strength (FigCraft 4 Segments Gauge + Dynamic Label) -->
          <div class="flex flex-col gap-1 text-left">
            <div class="grid grid-cols-4 gap-1.5 h-1">
              <div
                class="h-full rounded-[2px] transition-[width,left,transform,background-color,border-color] duration-300"
                :style="{ backgroundColor: strengthScore >= 1 ? strengthColor : '#282824' }"
              ></div>
              <div
                class="h-full rounded-[2px] transition-[width,left,transform,background-color,border-color] duration-300"
                :style="{ backgroundColor: strengthScore >= 2 ? strengthColor : '#282824' }"
              ></div>
              <div
                class="h-full rounded-[2px] transition-[width,left,transform,background-color,border-color] duration-300"
                :style="{ backgroundColor: strengthScore >= 3 ? strengthColor : '#282824' }"
              ></div>
              <div
                class="h-full rounded-[2px] transition-[width,left,transform,background-color,border-color] duration-300"
                :style="{ backgroundColor: strengthScore >= 4 ? strengthColor : '#282824' }"
              ></div>
            </div>
            <div
              class="text-[11px] font-medium transition-colors duration-200"
              :style="{ color: form.password ? strengthColor : '#71717A' }"
            >
              {{ form.password ? strengthLabel : 'Minimal 8 karakter dengan kombinasi huruf dan angka.' }}
            </div>
          </div>

          <!-- [8589942331] row_tos (Terms of Service Agreement Checkbox) -->
          <div class="pt-1 text-left">
            <label class="flex items-start gap-2.5 select-none cursor-pointer group">
              <input
                type="checkbox"
                v-model="form.agreeTos"
                class="sr-only"
              />
              <div
                class="w-4 h-4 rounded-[4px] border shrink-0 mt-0.5 flex items-center justify-center transition-colors"
                :class="form.agreeTos ? 'bg-[#D5FF40] border-[#D5FF40]' : 'bg-[#131313] border-white/20 group-hover:border-white/40'"
              >
                <span v-if="form.agreeTos" class="material-symbols-rounded text-[#191917] text-[15px] font-bold select-none leading-none">check</span>
              </div>
              <span class="text-[11px] leading-[17px] text-[#C0C2B8] group-hover:text-white transition-colors">
                Saya menyetujui Ketentuan Layanan dan Kebijakan Privasi.
              </span>
            </label>
            <span v-if="errors.tos" class="text-[11px] text-[#EF4444] block mt-1">
              {{ errors.tos }}
            </span>
          </div>

          <!-- [8589942335] btn_register_submit (Height: 46px, r:8, fill:#D5FF40, text:#191917) -->
          <button
            type="submit"
            :disabled="isLoading || !form.agreeTos"
            class="h-[46px] w-full rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] active:scale-[0.99] text-[#191917] font-semibold text-[14px] flex items-center justify-center transition-[background-color,border-color,color,transform] disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer mt-1"
          >
            <span v-if="!isLoading">Buat Akun</span>
            <div v-else class="flex items-center gap-2 text-[#191917]">
              <span class="material-symbols-rounded animate-spin text-[16px] text-[#191917]">progress_activity</span>
              <span>Mendaftarkan Akun...</span>
            </div>
          </button>
        </form>

        <!-- [8589942337] row_divider ("atau lanjutkan dengan") -->
        <div class="flex items-center gap-3 my-0.5">
          <span class="flex-1 h-[1px] bg-white/[0.08]"></span>
          <span class="text-[11px] text-[#71717A] select-none font-normal">
            atau lanjutkan dengan
          </span>
          <span class="flex-1 h-[1px] bg-white/[0.08]"></span>
        </div>

        <!-- [8589942341] btn_google_sso (Height: 40-44px, r:8, fill:#131313, border:white/[0.08]) -->
        <button
          type="button"
          :disabled="isLoading"
          @click="handleGoogleSSO"
          class="h-11 w-full rounded-[8px] bg-[#141413] hover:bg-[#1a1a18] border border-white/[0.08] hover:border-white/20 text-white font-medium text-[13px] flex items-center justify-center gap-2.5 transition-[background-color,border-color,color,transform] active:scale-[0.99] cursor-pointer"
        >
          <!-- Official Google G Icon -->
          <svg class="w-4 h-4 shrink-0" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
            <path
              fill="#4285F4"
              d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
            />
            <path
              fill="#34A853"
              d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
            />
            <path
              fill="#FBBC05"
              d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"
            />
            <path
              fill="#EA4335"
              d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"
            />
          </svg>
          <span>Lanjutkan dengan Google</span>
        </button>

        <!-- [8589942343] row_footer_login -->
        <div class="flex items-center justify-center gap-1.5 text-[12px] pt-1">
          <span class="text-[#C0C2B8]">Sudah punya akun?</span>
          <router-link
            to="/login"
            class="text-[#D5FF40] font-semibold hover:underline focus:outline-none focus-visible:underline"
          >
            Masuk
          </router-link>
        </div>

      </section>

    </main>

    <!-- Bottom Aesthetic Spacer (Keep frame centered at 1440x960 desktop ratio) -->
    <footer class="h-6 w-full shrink-0"></footer>
  </div>
</template>
