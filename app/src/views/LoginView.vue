<script setup>
import { ref, reactive, onMounted } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import Navbar from '../components/Navbar.vue';
import { api, setAuthData } from '../api/client';
import { loginWithGoogle } from '../utils/googleAuth';

const router = useRouter();
const route = useRoute();

// Form Fields
const form = reactive({
  email: '',
  password: '',
  rememberMe: true,
  totpCode: '',
});

// UI & Interaction States
const showPassword = ref(false);
const isLoading = ref(false);
const attemptsLeft = ref(3);
const totpRequired = ref(false);

// Validation & Error States (FigCraft 5-state depth: Default, Active/Focus, Processing, Populated, Error)
const errors = reactive({
  email: '',
  password: '',
  globalTitle: '',
  globalMessage: '',
});

// Password Recovery View/Modal (Screen_Auth_03_Password_Recovery)
const showRecovery = ref(false);
const recoveryEmail = ref('');
const recoveryLoading = ref(false);
const recoverySuccess = ref(false);
const recoveryMessage = ref('');
const recoveryError = ref('');

onMounted(() => {
  // Check remembered email
  const savedEmail = localStorage.getItem('vs_remembered_email');
  if (savedEmail) {
    form.email = savedEmail;
    form.rememberMe = true;
  }
});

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
  return '';
}

function clearGlobalError() {
  errors.globalTitle = '';
  errors.globalMessage = '';
}

async function handleLogin() {
  clearGlobalError();

  // Validate fields
  errors.email = validateEmail(form.email);
  errors.password = validatePassword(form.password);

  if (errors.email || errors.password) {
    return;
  }

  isLoading.value = true;

  try {
    const data = await api.login(
      form.email.trim(),
      form.password,
      totpRequired.value ? form.totpCode.trim() : undefined,
    );

    // Persist remember me preference
    if (form.rememberMe) {
      localStorage.setItem('vs_remembered_email', form.email.trim());
    } else {
      localStorage.removeItem('vs_remembered_email');
    }

    // Notify application of auth state change
    window.dispatchEvent(new Event('auth-change'));
    window.dispatchEvent(new Event('storage'));

    // Redirect to requested page or studio default
    const target = route.query.redirect || '/studio';
    router.push(target);
  } catch (err) {
    console.error('Login authentication error:', err);

    // FigCraft Error State mapping (Screen_Auth_01_Login_Error)
    if (err.status === 401) {
      attemptsLeft.value = Math.max(0, attemptsLeft.value - 1);
      errors.globalTitle = totpRequired.value ? 'Kode 2FA Tidak Valid' : 'Kredensial Tidak Cocok';
      errors.globalMessage = totpRequired.value
        ? (err.message || 'Kode Authenticator 6-digit atau kode cadangan tidak cocok.')
        : (attemptsLeft.value > 0
          ? `Email atau kata sandi salah. Sisa ${attemptsLeft.value} percobaan.`
          : 'Batas percobaan terlampaui. Silakan gunakan pemulihan kata sandi.');
    } else if (err.status === 403 && String(err.message || '').includes('TOTP_REQUIRED')) {
      totpRequired.value = true;
      errors.globalTitle = 'Verifikasi Dua Faktor (2FA)';
      errors.globalMessage = 'Masukkan 6 digit kode Authenticator atau kode cadangan Anda.';
    } else if (err.status === 403) {
      errors.globalTitle = 'Akun Ditangguhkan';
      errors.globalMessage = err.message || 'Akun Anda ditangguhkan oleh administrator. Hubungi tim dukungan.';
    } else if (err.status === 422) {
      errors.globalTitle = 'Data Tidak Valid';
      errors.globalMessage = 'Periksa kembali kelengkapan format email dan kata sandi Anda.';
    } else {
      errors.globalTitle = 'Gangguan Koneksi Server';
      errors.globalMessage = err.message || 'Gagal terhubung ke server backend VocalSense. Pastikan layanan aktif.';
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
    const target = route.query.redirect || '/studio';
    router.push(target);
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

async function handleRecoverySubmit() {
  recoveryError.value = '';
  const emailErr = validateEmail(recoveryEmail.value);
  if (emailErr) {
    recoveryError.value = emailErr;
    return;
  }

  recoveryLoading.value = true;
  try {
    const res = await api.forgotPassword(recoveryEmail.value.trim());
    recoverySuccess.value = true;
    recoveryMessage.value = res.message || 'Tautan pemulihan kata sandi telah dikirim ke email Anda.';
  } catch (err) {
    recoverySuccess.value = true; // Protect enumeration
    recoveryMessage.value = 'Jika email terdaftar, tautan pemulihan telah dikirim.';
  } finally {
    recoveryLoading.value = false;
  }
}

function openRecovery() {
  recoveryEmail.value = form.email.trim();
  recoverySuccess.value = false;
  recoveryError.value = '';
  recoveryMessage.value = '';
  showRecovery.value = true;
}

function closeRecovery() {
  showRecovery.value = false;
}
</script>

<template>
  <div class="min-h-screen bg-[#0F0F0F] text-white font-['Poppins'] flex flex-col justify-between selection:bg-[#D5FF40] selection:text-[#0F0F0F] antialiased">
    <!-- Canonical Top Navbar -->
    <Navbar />

    <!-- Main Content Area: Centered Chassis Container -->
    <main class="flex-1 flex items-center justify-center p-4 sm:p-6 lg:p-8">
      
      <!-- VIEW A: LOGIN CHASSIS (Screen_Auth_01_Login / Screen_Auth_01_Login_Error) -->
      <section
        v-if="!showRecovery"
        aria-labelledby="login-heading"
        class="w-full max-w-[440px] rounded-[16px] bg-[#191917] border border-white/[0.08] shadow-[0_24px_48px_rgba(0,0,0,0.6)] p-7 sm:p-9 sm:py-10 flex flex-col gap-[18px] transition-colors duration-200"
      >
        <!-- [8589943046] hdr_group -->
        <div class="flex flex-col gap-1.5 text-left">
          <h1 id="login-heading" class="text-[22px] leading-tight font-semibold text-white tracking-tight">
            Masuk ke Studio Vokal
          </h1>
          <p class="text-[13px] leading-[19px] text-[#8E8E93]">
            Akses sesi rekaman, kurva intonasi, dan analitik bio-akustik.
          </p>
        </div>

        <!-- [8589943085] alert_banner (FigCraft Screen_Auth_01_Login_Error) -->
        <div
          v-if="errors.globalTitle"
          role="alert"
          class="rounded-[8px] bg-[#221212] border border-[#EF4444]/30 p-3.5 flex items-start gap-3 transition-colors animate-in fade-in slide-in-from-top-1"
        >
          <!-- Alert Icon -->
          <span class="material-symbols-rounded text-[#EF4444] text-[18px] shrink-0 mt-0.5 select-none" aria-hidden="true">error</span>
          <div class="flex flex-col gap-0.5 text-left">
            <span class="text-[13px] font-semibold text-[#EF4444] leading-tight">
              {{ errors.globalTitle }}
            </span>
            <span class="text-[12px] leading-[17px] text-[#FCA5A5]">
              {{ errors.globalMessage }}
            </span>
          </div>
        </div>

        <!-- Form Elements -->
        <form @submit.prevent="handleLogin" novalidate class="flex flex-col gap-[18px]">
          
          <!-- [8589943054] group_email -->
          <div class="flex flex-col gap-2 text-left">
            <div class="flex items-center justify-between">
              <label for="email" class="text-[12px] font-medium text-[#A0A09A]">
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
                id="email"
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

          <!-- [8589943058] group_password -->
          <div class="flex flex-col gap-2 text-left">
            <div class="flex items-center justify-between">
              <label for="password" class="text-[12px] font-medium text-[#A0A09A]">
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
                id="password"
                v-model="form.password"
                :type="showPassword ? 'text' : 'password'"
                autocomplete="current-password"
                required
                placeholder="Masukkan kata sandi"
                :aria-invalid="!!errors.password"
                class="w-full bg-transparent text-[14px] text-white placeholder:text-[#6E7179] outline-none font-sans font-normal tracking-wide"
                @input="errors.password = ''"
              />
              <!-- [8589943062] icon_eye toggle -->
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

          <!-- Optional 2FA Authenticator Code Input -->
          <div v-if="totpRequired" class="flex flex-col gap-2 text-left">
            <label for="totp-code" class="text-[12px] font-medium text-[#D5FF40]">
              Kode Authenticator 2FA / Kode Cadangan
            </label>
            <div class="h-11 rounded-[8px] bg-[#131313] border border-[#D5FF40]/60 px-3.5 flex items-center">
              <input
                id="totp-code"
                v-model="form.totpCode"
                type="text"
                inputmode="numeric"
                autocomplete="one-time-code"
                placeholder="123456 atau kode cadangan"
                class="w-full bg-transparent text-[14px] text-white placeholder:text-[#6E7179] outline-none font-mono tabular-nums tracking-wider"
              />
            </div>
          </div>

          <!-- [8589943063] row_options: Remember Me + Forgot Password -->
          <div class="flex items-center justify-between text-[12px] pt-0.5">
            <!-- [8589943064] group_remember -->
            <label class="flex items-center gap-2 select-none cursor-pointer group">
              <input
                type="checkbox"
                v-model="form.rememberMe"
                class="sr-only"
              />
              <div
                class="w-4 h-4 rounded-[4px] border flex items-center justify-center transition-colors"
                :class="form.rememberMe ? 'bg-[#D5FF40] border-[#D5FF40]' : 'bg-[#131313] border-white/20 group-hover:border-white/40'"
              >
                <span v-if="form.rememberMe" class="material-symbols-rounded text-[#191917] text-[15px] font-bold select-none leading-none">check</span>
              </div>
              <span class="text-[#A0A09A] group-hover:text-white transition-colors text-[12px]">
                Ingat saya di perangkat ini
              </span>
            </label>

            <!-- [8589943068] lnk_forgot -->
            <button
              type="button"
              @click="openRecovery"
              class="text-[#D5FF40] hover:underline font-medium text-[12px] transition-colors focus:outline-none focus-visible:underline"
            >
              Lupa kata sandi?
            </button>
          </div>

          <!-- [8589943069] btn_login_submit (Height: 46px, r:8, #D5FF40, text:#191917 14px SemiBold) -->
          <button
            type="submit"
            :disabled="isLoading"
            class="h-[46px] w-full rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] active:scale-[0.99] text-[#191917] font-semibold text-[14px] flex items-center justify-center transition-[background-color,border-color,color,transform] disabled:opacity-60 disabled:cursor-not-allowed cursor-pointer"
          >
            <span v-if="!isLoading">Masuk</span>
            <div v-else class="flex items-center gap-2 text-[#191917]">
              <span class="material-symbols-rounded animate-spin text-[16px] text-[#191917]">progress_activity</span>
              <span>Memverifikasi...</span>
            </div>
          </button>
        </form>

        <!-- [8589943071] row_divider ("atau lanjutkan dengan") -->
        <div class="flex items-center gap-3 my-0.5">
          <span class="flex-1 h-[1px] bg-white/[0.08]"></span>
          <span class="text-[11px] text-[#71717A] select-none font-normal">
            atau lanjutkan dengan
          </span>
          <span class="flex-1 h-[1px] bg-white/[0.08]"></span>
        </div>

        <!-- [8589943075] btn_google_sso (Height: 44px, r:8, fill:#141413, border:white/[0.08]) -->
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

        <!-- [8589943078] row_footer_signup -->
        <div class="flex items-center justify-center gap-1.5 text-[12px] pt-1">
          <span class="text-[#8E8E93]">Belum punya akun?</span>
          <router-link
            to="/register"
            class="text-[#D5FF40] font-semibold hover:underline focus:outline-none focus-visible:underline"
          >
            Daftar
          </router-link>
        </div>

        <!-- [8589943081] sec_note (Poppins Regular 11px, fill:#71717A) -->
        <p class="text-[11px] leading-[16px] text-[#71717A] text-center max-w-[360px] mx-auto pt-1 select-none">
          Enkripsi Audio: Pemrosesan pitch berjalan lokal di peramban. Audio aman.
        </p>
      </section>

      <!-- VIEW B: PASSWORD RECOVERY (Screen_Auth_03_Password_Recovery [8589942101]) -->
      <section
        v-else
        aria-labelledby="recovery-heading"
        class="w-full max-w-[440px] rounded-[16px] bg-[#191917] border border-white/[0.08] shadow-[0_24px_48px_rgba(0,0,0,0.6)] p-7 sm:p-9 sm:py-10 flex flex-col gap-[18px] transition-colors duration-200"
      >
        <!-- [8589942347] hdr_group -->
        <div class="flex flex-col gap-1.5 text-left">
          <h1 id="recovery-heading" class="text-[22px] leading-tight font-bold text-white tracking-tight">
            Reset Kata Sandi
          </h1>
          <p class="text-[12px] leading-relaxed text-[#C0C2B8]">
            Masukkan email terdaftar untuk menerima tautan reset kata sandi.
          </p>
        </div>

        <!-- Feedback Card: Success [8589942356] -->
        <div
          v-if="recoverySuccess"
          class="rounded-[10px] bg-[#142313] border border-[#22C55E]/30 p-4 text-left flex items-start gap-3"
        >
          <span class="material-symbols-rounded text-[#22C55E] text-[20px] shrink-0 mt-0.5 select-none">check_circle</span>
          <div class="flex flex-col gap-1">
            <span class="text-[13px] font-semibold text-[#22C55E]">Tautan Pemulihan Dikirim</span>
            <span class="text-[12px] text-[#86EFAC] leading-relaxed">
              {{ recoveryMessage }}
            </span>
          </div>
        </div>

        <!-- Recovery Form -->
        <form v-if="!recoverySuccess" @submit.prevent="handleRecoverySubmit" novalidate class="flex flex-col gap-4">
          <div class="flex flex-col gap-2 text-left">
            <div class="flex items-center justify-between">
              <label for="recovery-email" class="text-[12px] font-medium text-[#A0A09A]">
                Alamat Email Terdaftar
              </label>
              <span v-if="recoveryError" class="text-[11px] text-[#EF4444]">
                {{ recoveryError }}
              </span>
            </div>
            <div
              class="h-11 rounded-[8px] bg-[#131313] border px-3.5 flex items-center transition-colors"
              :class="recoveryError ? 'border-[#EF4444]' : 'border-white/[0.08] focus-within:border-[#D5FF40]'"
            >
              <input
                id="recovery-email"
                v-model="recoveryEmail"
                type="email"
                autocomplete="email"
                required
                placeholder="nama@email.com"
                class="w-full bg-transparent text-[14px] text-white placeholder:text-[#6E7179] outline-none font-sans"
              />
            </div>
          </div>

          <!-- [8589942354] btn_submit_recovery -->
          <button
            type="submit"
            :disabled="recoveryLoading"
            class="h-[46px] w-full rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] font-semibold text-[14px] flex items-center justify-center transition-colors disabled:opacity-60 cursor-pointer"
          >
            <span v-if="!recoveryLoading">Kirim Tautan Reset</span>
            <div v-else class="flex items-center gap-2 text-[#191917]">
              <span class="material-symbols-rounded animate-spin text-[16px] text-[#191917]">progress_activity</span>
              <span>Mengirim...</span>
            </div>
          </button>
        </form>

        <!-- [8589942362] help_note -->
        <p class="text-[11px] text-[#6B7280] text-center pt-1 select-none">
          Butuh bantuan? Hubungi <a href="mailto:support@vocalsense.ai" class="text-[#D5FF40] hover:underline">support@vocalsense.ai</a>
        </p>

        <!-- [8589942650] link_back_login -->
        <button
          type="button"
          @click="closeRecovery"
          class="h-8 flex items-center justify-center gap-1.5 text-[#D5FF40] text-[12.5px] font-semibold hover:underline transition-colors cursor-pointer focus:outline-none focus-visible:underline"
        >
          <span class="material-symbols-rounded text-[16px] select-none">arrow_back</span>
          <span>Kembali ke Masuk</span>
        </button>
      </section>

    </main>

    <!-- Bottom Aesthetic Spacer (Keep frame centered at 1440x960 desktop ratio) -->
    <footer class="h-6 w-full shrink-0"></footer>
  </div>
</template>
