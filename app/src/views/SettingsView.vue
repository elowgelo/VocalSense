<template>
  <div class="settings-view min-h-screen bg-[#0F0F0F] text-white font-['Poppins'] px-4 sm:px-8 py-6 flex flex-col gap-5 selection:bg-[#D5FF40] selection:text-[#0F0F0F]">
    <!-- Top_Nav (48px) -->
    <header class="h-12 flex items-center justify-between gap-2 sm:gap-4">
      <div class="flex items-center gap-2 sm:gap-2.5 min-w-0">
        <button
          type="button"
          data-testid="settings-burger-btn"
          @click="isNavOpen = true"
          class="w-8 h-8 rounded-[6px] bg-[#131313] border border-[#282824] hover:border-[#3E520A] hover:text-[#D5FF40] flex items-center justify-center text-white transition-colors cursor-pointer shrink-0"
          title="Menu Studio"
        >
          <span class="material-symbols-rounded text-[18px]">menu</span>
        </button>
        <router-link
          to="/profile"
          class="h-8 px-2.5 sm:px-3 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 text-[11px] font-medium text-white flex items-center whitespace-nowrap shrink-0 transition-colors"
        >
          <span class="sm:hidden">Profil</span>
          <span class="hidden sm:inline">Profil Vokalis</span>
        </router-link>
        <router-link
          to="/studio"
          class="hidden sm:flex h-8 px-3 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 text-[11px] font-medium text-[#C0C2B8] hover:text-white items-center whitespace-nowrap shrink-0 transition-colors"
        >
          Studio Rekam
        </router-link>
        <span class="text-[#52525B] text-xs hidden md:inline">/</span>
        <span class="hidden sm:inline text-[13px] font-semibold text-white truncate">Pengaturan Studio</span>
      </div>

      <div class="flex items-center gap-2 sm:gap-2.5 shrink-0">
        <span class="h-[30px] px-2.5 rounded-[8px] bg-[#131313] border border-[#282824] text-[11px] text-[#A1A1AA] hidden sm:flex items-center whitespace-nowrap">
          {{ saveStatusLabel }}
        </span>
        <button
          type="button"
          :disabled="isSaving"
          @click="saveAllSettings"
          class="h-[34px] px-3 sm:px-4 rounded-[8px] bg-[#D5FF40] hover:bg-[#c8f230] disabled:opacity-60 text-[#191917] text-[11px] font-semibold flex items-center whitespace-nowrap transition-colors cursor-pointer"
        >
          <span class="sm:hidden">{{ isSaving ? 'Menyimpan...' : 'Simpan' }}</span>
          <span class="hidden sm:inline">{{ isSaving ? 'Menyimpan...' : 'Simpan Perubahan' }}</span>
        </button>
      </div>
    </header>

    <!-- Banner -->
    <div class="flex flex-col gap-1">
      <h1 class="text-base font-bold text-white">Pengaturan Studio</h1>
      <p class="text-[11px] text-[#C0C2B8]">
        Kelola profil, keamanan autentikasi, perangkat audio, dan langganan.
      </p>
    </div>

    <!-- Global Toast Feedback -->
    <div
      v-if="toast.message"
      class="rounded-[10px] px-4 py-2.5 text-xs flex items-center justify-between border"
      :class="toast.isError ? 'bg-[#240A0A] border-[#EF4444]/40 text-[#FCA5A5]' : 'bg-[#1F2605] border-[#3E520A] text-[#D5FF40]'"
    >
      <span>{{ toast.message }}</span>
      <button type="button" class="cursor-pointer text-[#A1A1AA] hover:text-white" @click="toast.message = ''" aria-label="Tutup notifikasi">
        <span class="material-symbols-rounded text-[14px]">close</span>
      </button>
    </div>

    <!-- Main_Split -->
    <div class="grid grid-cols-1 lg:grid-cols-[260px_1fr] gap-6 items-start">
      <!-- Left Sticky Sidebar -->
      <aside class="lg:sticky lg:top-6 flex flex-col gap-4">
        <!-- Mini_User -->
        <router-link
          to="/profile"
          class="h-16 rounded-[10px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40]/60 px-3.5 flex items-center gap-3 transition-colors"
        >
          <div class="w-10 h-10 rounded-full bg-[#131313] border border-[#D5FF40] overflow-hidden flex items-center justify-center shrink-0 text-xs font-bold text-white">
            <UserAvatar :src="form.avatar_url" :alt="form.name || 'Vokalis'" :initials="initials" />
          </div>
          <div class="min-w-0">
            <div class="text-xs font-semibold text-white truncate">{{ form.name || 'Vokalis' }}</div>
            <div class="text-[10.5px] text-[#8E8E93] truncate">
              {{ form.voice_type }}, {{ form.institution || 'Studio Mandiri' }}
            </div>
          </div>
        </router-link>

        <!-- Nav_List -->
        <nav class="rounded-[10px] bg-[#191917] border border-[#282824] p-2 flex flex-col gap-1">
          <button
            v-for="item in navItems"
            :key="item.id"
            type="button"
            @click="scrollToSection(item.id)"
            class="h-9 px-3 rounded-[8px] text-left text-xs font-medium flex items-center gap-2.5 transition-colors cursor-pointer"
            :class="activeSection === item.id ? 'bg-[#1F2605] text-[#D5FF40] font-semibold' : 'text-[#C0C2B8] hover:bg-[#131313] hover:text-white'"
          >
            <span class="w-1.5 h-1.5 rounded-full" :class="activeSection === item.id ? 'bg-[#D5FF40]' : 'bg-[#52525B]'"></span>
            <span>{{ item.label }}</span>
          </button>
        </nav>

        <!-- Telem_Card -->
        <div class="rounded-[10px] bg-[#191917] border border-[#282824] p-3.5 flex flex-col gap-2 text-[11px]">
          <div class="text-xs font-semibold text-[#D5FF40] pb-1 border-b border-[#282824]">
            Status Sistem
          </div>
          <div class="flex justify-between">
            <span class="text-[#8E8E93]">Audio Engine</span>
            <span class="text-white font-medium">{{ Math.round((form.preferred_sample_rate || 48000) / 1000) }} kHz</span>
          </div>
          <div class="flex justify-between">
            <span class="text-[#8E8E93]">Latensi Hardware</span>
            <span class="text-white font-medium">{{ computedLatencyMs }} ms</span>
          </div>
          <div class="flex justify-between">
            <span class="text-[#8E8E93]">Cloud Storage</span>
            <span class="text-white font-medium">{{ formatBytes(storageStats.used) }} / {{ formatBytes(storageStats.quota) }}</span>
          </div>
          <div class="flex justify-between">
            <span class="text-[#8E8E93]">Status Akun</span>
            <span class="text-[#D5FF40] font-semibold">Paket {{ userMeta.tier }} Aktif</span>
          </div>
        </div>

        <button
          type="button"
          @click="handleLogout"
          class="h-9 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#EF4444]/60 text-xs font-medium text-[#FCA5A5] transition-colors cursor-pointer"
        >
          Keluar Akun
        </button>
      </aside>

      <!-- Settings_Stack -->
      <main class="flex flex-col gap-5">
        <!-- Card 1: Profil Vokalis -->
        <section id="profil" class="rounded-[16px] bg-[#191917] border border-[#282824] px-6 py-5 flex flex-col gap-4 shadow-[0_4px_14px_rgba(0,0,0,0.44)]">
          <div class="flex items-center justify-between gap-2">
            <h2 class="text-[13px] font-semibold text-white">Profil Vokalis</h2>
            <span class="px-2 py-0.5 rounded-[6px] bg-[#1F2605] text-[#D5FF40] text-[10px] font-semibold">
              Terverifikasi
            </span>
          </div>

          <div class="flex flex-wrap items-center gap-4">
            <div class="w-14 h-14 rounded-full bg-[#131313] border-2 border-[#D5FF40] overflow-hidden flex items-center justify-center shrink-0 text-base font-bold text-white">
              <UserAvatar :src="form.avatar_url" :alt="form.name || 'Vokalis'" :initials="initials" />
            </div>
            <div class="flex flex-col gap-1.5">
              <span class="text-[11px] text-[#A1A1AA]">Foto Profil (PNG, JPG, WebP maks 5 MB)</span>
              <div class="flex items-center gap-2">
                <input ref="avatarInputRef" type="file" accept="image/png,image/jpeg,image/webp" class="hidden" @change="handleAvatarUpload" />
                <button
                  type="button"
                  :disabled="avatarBusy"
                  @click="avatarInputRef?.click()"
                  class="h-8 px-3 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 text-[11px] font-medium text-white cursor-pointer transition-colors"
                >
                  {{ avatarBusy ? 'Mengunggah...' : 'Unggah Foto Baru' }}
                </button>
                <button
                  v-if="form.avatar_url"
                  type="button"
                  :disabled="avatarBusy"
                  @click="handleAvatarDelete"
                  class="h-8 px-3 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#EF4444]/60 text-[11px] font-medium text-[#FCA5A5] cursor-pointer transition-colors"
                >
                  Hapus
                </button>
              </div>
            </div>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div class="flex flex-col gap-1.5">
              <label class="text-[11px] text-[#A1A1AA]">Nama Lengkap</label>
              <input v-model="form.name" @input="markDirty" type="text" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white" />
            </div>
            <div class="flex flex-col gap-1.5">
              <label class="text-[11px] text-[#A1A1AA]">Username Publik (@handle)</label>
              <input v-model="form.username" @input="markDirty" type="text" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white" />
            </div>
            <div class="flex flex-col gap-1.5">
              <label class="text-[11px] text-[#A1A1AA]">Klasifikasi Fach Vokal</label>
              <select v-model="form.voice_type" @change="markDirty" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white cursor-pointer">
                <option value="Basso Profondo">Basso Profondo (D2 – C4)</option>
                <option value="Baritono Drammatico">Baritono Drammatico (G2 – E4)</option>
                <option value="Tenore Lirico">Tenore Lirico (C3 – A4)</option>
                <option value="Contralto">Contralto (F3 – F5)</option>
                <option value="Mezzo-Soprano">Mezzo-Soprano (A3 – A5)</option>
                <option value="Soprano Lirico">Soprano Lirico (C4 – C6)</option>
              </select>
            </div>
            <div class="flex flex-col gap-1.5">
              <label class="text-[11px] text-[#A1A1AA]">Email Konservatori / Akun</label>
              <input :value="`${userMeta.email} (Terverifikasi)`" disabled type="text" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] text-[#71717A] cursor-not-allowed" />
            </div>
            <div class="flex flex-col gap-1.5 md:col-span-2">
              <label class="text-[11px] text-[#A1A1AA]">Institusi / Studio Vokal</label>
              <input v-model="form.institution" @input="markDirty" type="text" placeholder="Contoh: The Juilliard School, Vocal Arts" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white" />
            </div>
            <div class="flex flex-col gap-1.5 md:col-span-2">
              <label class="text-[11px] text-[#A1A1AA]">Bio Singkat Vokalis</label>
              <textarea v-model="form.bio" @input="markDirty" rows="2" placeholder="Ceritakan fokus teknik vokal, repertoar, dan target latihan Anda..." class="p-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white resize-none"></textarea>
            </div>
          </div>
        </section>

        <!-- Card 2: Keamanan Akun -->
        <section id="keamanan" class="rounded-[16px] bg-[#191917] border border-[#282824] px-6 py-5 flex flex-col gap-4 shadow-[0_4px_14px_rgba(0,0,0,0.44)]">
          <div class="flex items-center justify-between gap-2">
            <h2 class="text-[13px] font-semibold text-white">Keamanan Akun</h2>
            <span
              class="px-2 py-0.5 rounded-[6px] text-[10px] font-semibold"
              :class="totpEnabled ? 'bg-[#1F2605] text-[#D5FF40]' : 'bg-[#131313] border border-[#282824] text-[#A1A1AA]'"
            >
              {{ totpEnabled ? '2FA Aktif' : '2FA Nonaktif' }}
            </span>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div class="flex flex-col gap-1.5">
              <label class="text-[11px] text-[#A1A1AA]">Sandi Saat Ini</label>
              <input v-model="pwdForm.current" type="password" placeholder="Masukkan sandi saat ini" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white" />
            </div>
            <div class="flex flex-col gap-1.5">
              <label class="text-[11px] text-[#A1A1AA]">Sandi Baru (Minimal 8 Karakter)</label>
              <input v-model="pwdForm.next" type="password" placeholder="Minimal 8 karakter" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white" />
            </div>
          </div>

          <div class="flex items-center justify-between gap-2">
            <button
              type="button"
              :disabled="pwdBusy"
              @click="handleChangePassword"
              class="h-9 px-4 rounded-[8px] bg-[#D5FF40] hover:bg-[#c8f230] disabled:opacity-60 text-[#191917] text-xs font-semibold cursor-pointer transition-colors"
            >
              {{ pwdBusy ? 'Memperbarui...' : 'Perbarui Sandi' }}
            </button>
            <span class="text-[11px] text-[#71717A]">Gunakan sandi unik minimal 8 karakter</span>
          </div>

          <!-- 2FA Row -->
          <div class="rounded-[10px] bg-[#131313] border border-[#282824] p-4 flex flex-col gap-3">
            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <div class="text-xs font-semibold text-white">Autentikasi Dua Faktor (2FA Authenticator)</div>
                <div class="text-[11px] text-[#8E8E93]">Verifikasi 6 digit TOTP saat masuk dari perangkat baru.</div>
              </div>
              <div class="flex items-center gap-2 shrink-0">
                <button
                  type="button"
                  @click="totpEnabled ? (showDisable2FA = !showDisable2FA) : startSetup2FA()"
                  class="h-8 px-3 rounded-[8px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40]/60 text-[11px] font-medium text-white cursor-pointer transition-colors"
                >
                  {{ totpEnabled ? 'Nonaktifkan 2FA' : 'Konfigurasi 2FA' }}
                </button>
                <button
                  v-if="totpEnabled"
                  type="button"
                  @click="loadBackupCodes(false)"
                  class="h-8 px-3 rounded-[8px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40]/60 text-[11px] font-medium text-white cursor-pointer transition-colors"
                >
                  Kode Cadangan
                </button>
              </div>
            </div>

            <!-- Setup 2FA Drawer -->
            <div v-if="totpSetup.secret" class="pt-3 border-t border-[#282824] flex flex-col gap-3 text-xs">
              <p class="text-[11px] text-[#C0C2B8]">
                Masukkan secret key berikut ke aplikasi Authenticator (Google Authenticator / Authy / 1Password), lalu ketik kode 6 digit untuk aktivasi:
              </p>
              <div class="flex flex-wrap items-center gap-2">
                <span class="px-3 py-1.5 rounded-[6px] bg-[#0F0F0F] border border-[#282824] text-[#D5FF40] tabular-nums text-xs select-all">
                  {{ totpSetup.secret }}
                </span>
                <button type="button" @click="copyText(totpSetup.secret)" class="h-8 px-2.5 rounded-[6px] bg-[#191917] border border-[#282824] text-[11px] text-white cursor-pointer">
                  Salin Secret
                </button>
              </div>
              <div class="flex items-center gap-2">
                <input v-model="totpVerifyCode" type="text" inputmode="numeric" maxlength="6" placeholder="Kode 6 digit" class="h-9 w-40 px-3 rounded-[8px] bg-[#0F0F0F] border border-[#282824] focus:border-[#D5FF40] outline-none text-white font-mono tabular-nums tracking-wider" />
                <button type="button" @click="confirmVerify2FA" class="h-9 px-3.5 rounded-[8px] bg-[#D5FF40] text-[#191917] text-xs font-semibold cursor-pointer">
                  Aktifkan 2FA
                </button>
              </div>
            </div>

            <!-- Disable 2FA Drawer -->
            <div v-if="showDisable2FA && totpEnabled" class="pt-3 border-t border-[#282824] flex flex-wrap items-center gap-2 text-xs">
              <input v-model="totpDisableCode" type="text" placeholder="Kode 6 digit atau kode cadangan" class="h-9 w-60 px-3 rounded-[8px] bg-[#0F0F0F] border border-[#282824] focus:border-[#EF4444] outline-none text-white tabular-nums" />
              <button type="button" @click="confirmDisable2FA" class="h-9 px-3.5 rounded-[8px] bg-[#EF4444] text-white text-xs font-semibold cursor-pointer">
                Konfirmasi Nonaktifkan
              </button>
            </div>

            <!-- Backup Codes Drawer -->
            <div v-if="backupCodes.length > 0" class="pt-3 border-t border-[#282824] flex flex-col gap-2">
              <div class="flex items-center justify-between">
                <span class="text-[11px] text-[#D5FF40] font-semibold">Kode Cadangan Sekali Pakai (Simpan di tempat aman)</span>
                <button type="button" @click="loadBackupCodes(true)" class="text-[11px] text-[#A1A1AA] hover:text-white cursor-pointer">
                  Buat Ulang Kode
                </button>
              </div>
              <div class="grid grid-cols-2 sm:grid-cols-4 gap-2">
                <span v-for="c in backupCodes" :key="c" class="px-2.5 py-1.5 rounded-[6px] bg-[#0F0F0F] border border-[#282824] text-center tabular-nums text-[11px] text-white">
                  {{ c }}
                </span>
              </div>
            </div>
          </div>
        </section>

        <!-- Card 3: Perangkat Keras Audio -->
        <section id="audio" class="rounded-[16px] bg-[#191917] border border-[#282824] px-6 py-5 flex flex-col gap-4 shadow-[0_4px_14px_rgba(0,0,0,0.44)]">
          <div class="flex items-center justify-between gap-2">
            <h2 class="text-[13px] font-semibold text-white">Perangkat Keras Audio</h2>
            <button
              type="button"
              @click="requestMicPermissionAndList"
              class="px-2.5 py-1 rounded-[6px] bg-[#1F2605] text-[#D5FF40] text-[10px] font-semibold cursor-pointer"
            >
              Deteksi Perangkat WebAudio
            </button>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div class="flex flex-col gap-1.5">
              <label class="text-[11px] text-[#A1A1AA]">Mikrofon Utama</label>
              <select v-model="form.input_device_label" @change="markDirty" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white cursor-pointer">
                <option value="">Default Mikrofon Sistem</option>
                <option v-for="mic in audioInputs" :key="mic" :value="mic">{{ mic }}</option>
                <option v-if="form.input_device_label && !audioInputs.includes(form.input_device_label)" :value="form.input_device_label">
                  {{ form.input_device_label }}
                </option>
              </select>
            </div>
            <div class="flex flex-col gap-1.5">
              <label class="text-[11px] text-[#A1A1AA]">Output Monitor</label>
              <select v-model="form.output_device_label" @change="markDirty" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white cursor-pointer">
                <option value="">Default Speaker / Headphone</option>
                <option v-for="out in audioOutputs" :key="out" :value="out">{{ out }}</option>
                <option v-if="form.output_device_label && !audioOutputs.includes(form.output_device_label)" :value="form.output_device_label">
                  {{ form.output_device_label }}
                </option>
              </select>
            </div>
            <div class="flex flex-col gap-1.5">
              <label class="text-[11px] text-[#A1A1AA]">Frekuensi Sampel Studio dan Penalaan</label>
              <div class="grid grid-cols-2 gap-2">
                <select v-model.number="form.preferred_sample_rate" @change="markDirty" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white cursor-pointer">
                  <option :value="44100">44.1 kHz</option>
                  <option :value="48000">48 kHz Studio</option>
                  <option :value="96000">96 kHz Hi-Res</option>
                </select>
                <select v-model.number="form.tuning_standard_hz" @change="markDirty" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white cursor-pointer">
                  <option :value="432">A4 = 432 Hz</option>
                  <option :value="440">A4 = 440 Hz</option>
                  <option :value="442">A4 = 442 Hz</option>
                </select>
              </div>
            </div>
            <div class="flex flex-col gap-1.5">
              <label class="text-[11px] text-[#A1A1AA]">Buffer dan Latensi</label>
              <select v-model.number="form.preferred_buffer_size" @change="markDirty" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white cursor-pointer">
                <option :value="64">64 Samples (~1.3 ms)</option>
                <option :value="128">128 Samples (~2.7 ms)</option>
                <option :value="256">256 Samples (~5.3 ms)</option>
                <option :value="512">512 Samples (~10.7 ms)</option>
              </select>
            </div>
          </div>
        </section>

        <!-- Card 4: Target Latihan & Pembimbing AI -->
        <section id="target" class="rounded-[16px] bg-[#191917] border border-[#282824] px-6 py-5 flex flex-col gap-4 shadow-[0_4px_14px_rgba(0,0,0,0.44)]">
          <div class="flex items-center justify-between gap-2">
            <h2 class="text-[13px] font-semibold text-white">Target Latihan dan Pembimbing AI</h2>
            <span class="px-2 py-0.5 rounded-[6px] bg-[#1F2605] text-[#D5FF40] text-[10px] font-semibold">
              Silabus Adaptif
            </span>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div class="flex flex-col gap-1.5">
              <label class="text-[11px] text-[#A1A1AA]">Target Durasi Latihan Harian</label>
              <select v-model.number="form.daily_goal_minutes" @change="markDirty" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white cursor-pointer">
                <option :value="15">15 Menit / Hari</option>
                <option :value="30">30 Menit / Hari</option>
                <option :value="45">45 Menit / Hari</option>
                <option :value="60">60 Menit / Hari</option>
              </select>
            </div>
            <div class="flex flex-col gap-1.5">
              <label class="text-[11px] text-[#A1A1AA]">Waktu Pengingat Latihan (WIB)</label>
              <input v-model="form.reminder_time" @input="markDirty" type="time" class="h-10 px-3 rounded-[8px] bg-[#131313] border border-[#282824] focus:border-[#D5FF40] outline-none text-white" />
            </div>
          </div>
        </section>

        <!-- Card 5: Privasi & Visibilitas -->
        <section id="privasi" class="rounded-[16px] bg-[#191917] border border-[#282824] px-6 py-5 flex flex-col gap-3 shadow-[0_4px_14px_rgba(0,0,0,0.44)]">
          <div class="flex items-center justify-between gap-2">
            <h2 class="text-[13px] font-semibold text-white">Privasi dan Visibilitas</h2>
            <span class="px-2 py-0.5 rounded-[6px] bg-[#1F2605] text-[#D5FF40] text-[10px] font-semibold">
              {{ form.is_public_profile ? 'Profil Publik Aktif' : 'Mode Privat' }}
            </span>
          </div>

          <div
            v-for="sw in privacySwitches"
            :key="sw.key"
            class="rounded-[10px] bg-[#131313] border border-[#282824] px-4 py-3 flex items-center justify-between gap-4"
          >
            <div>
              <div class="text-xs font-semibold text-white">{{ sw.title }}</div>
              <div class="text-[11px] text-[#8E8E93]">{{ sw.desc }}</div>
            </div>
            <button
              type="button"
              role="switch"
              :aria-checked="form[sw.key]"
              @click="togglePrivacySwitch(sw.key)"
              class="w-11 h-6 rounded-full p-0.5 transition-colors cursor-pointer shrink-0 flex items-center"
              :class="form[sw.key] ? 'bg-[#D5FF40] justify-end' : 'bg-[#282824] justify-start'"
            >
              <span class="w-5 h-5 rounded-full bg-[#191917] shadow"></span>
            </button>
          </div>

          <div class="flex flex-wrap items-center justify-between gap-3 pt-1">
            <span class="text-[11px] text-[#8E8E93]">
              Sesi Studio Aktif Saat Ini: <strong class="text-white">{{ activeSessionsCount }} Perangkat</strong>
            </span>
            <button
              type="button"
              @click="handleRevokeOtherSessions"
              class="h-8 px-3 rounded-[8px] bg-[#240A0A] border border-[#EF4444]/40 hover:border-[#EF4444] text-[11px] font-semibold text-[#FCA5A5] cursor-pointer transition-colors"
            >
              Keluarkan Perangkat Lain
            </button>
          </div>
        </section>

        <!-- Card 6: Langganan & Cloud Storage -->
        <section id="tagihan" class="rounded-[16px] bg-[#191917] border border-[#282824] px-6 py-5 flex flex-col gap-4 shadow-[0_4px_14px_rgba(0,0,0,0.44)]">
          <div class="flex items-center justify-between gap-2">
            <h2 class="text-[13px] font-semibold text-white">Langganan dan Penyimpanan Cloud</h2>
            <div class="flex items-center gap-2">
              <span class="px-2 py-0.5 rounded-[6px] bg-[#1F2605] text-[#D5FF40] text-[10px] font-semibold">
                Paket {{ userMeta.tier }} Aktif
              </span>
              <router-link
                to="/billing?upgrade=1"
                class="h-7 px-2.5 rounded-[6px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#191917] text-[10.5px] font-semibold flex items-center transition-colors"
              >
                Kelola Paket
              </router-link>
            </div>
          </div>

          <!-- Storage Bar -->
          <div class="flex flex-col gap-2">
            <div class="flex items-center justify-between text-[11px]">
              <span class="text-[#C0C2B8]">Kapasitas Penyimpanan Cloud (Rekaman Audio dan Foto)</span>
              <span class="text-[#D5FF40] font-semibold">{{ formatBytes(storageStats.used) }} dari {{ formatBytes(storageStats.quota) }} ({{ storagePct }}%)</span>
            </div>
            <div class="h-2 w-full rounded-full bg-[#131313] overflow-hidden border border-[#282824]">
              <div class="h-full bg-[#D5FF40] transition-[width,left,transform,background-color,border-color]" :style="{ width: `${Math.max(storagePct, 1)}%` }"></div>
            </div>
          </div>

          <!-- Invoices List -->
          <div class="flex flex-col gap-2">
            <span class="text-[11px] font-medium text-[#A1A1AA]">Riwayat Faktur Pajak (PPN 11%)</span>

            <div v-if="invoices.length === 0" class="rounded-[10px] bg-[#131313] border border-[#282824] px-4 py-4 text-xs text-[#8E8E93] flex items-center justify-between">
              <span>Belum ada riwayat transaksi langganan berbayar.</span>
              <span class="text-[11px] text-[#D5FF40] font-medium">Paket Free Aktif</span>
            </div>

            <div
              v-for="inv in invoices"
              :key="inv.id"
              class="rounded-[10px] bg-[#131313] border border-[#282824] px-4 py-2.5 flex items-center justify-between gap-3 text-xs"
            >
              <div class="flex items-center gap-2.5 min-w-0">
                <span class="font-semibold text-white truncate">{{ inv.order_id }}</span>
                <span class="text-[#71717A] hidden sm:inline">{{ formatInvoiceDate(inv.created_at) }}</span>
                <span class="px-2 py-0.5 rounded-[5px] text-[10px] font-semibold" :class="inv.status === 'settled' ? 'bg-[#1F2605] text-[#D5FF40]' : 'bg-[#191917] text-[#A1A1AA]'">
                  {{ inv.status }}
                </span>
              </div>
              <div class="flex items-center gap-3 shrink-0">
                <span class="font-semibold text-white">Rp {{ Number(inv.amount || 0).toLocaleString('id-ID') }}</span>
                <button
                  type="button"
                  @click="api.downloadInvoiceDocument(inv.id, `${inv.order_id}.html`)"
                  class="h-7 px-2.5 rounded-[6px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#191917] text-[10.5px] font-semibold cursor-pointer transition-colors"
                >
                  Unduh Faktur
                </button>
              </div>
            </div>
          </div>

          <div class="flex flex-wrap items-center justify-between gap-2 pt-1">
            <span class="text-[11px] text-[#71717A]">Semua transaksi diproses secara terenkripsi dan patuh pajak PPN 11%.</span>
            <button
              v-if="invoices.length > 0"
              type="button"
              @click="api.downloadInvoicesZip()"
              class="h-8 px-3 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 text-[11px] font-medium text-white cursor-pointer transition-colors"
            >
              Unduh Semua Faktur ZIP
            </button>
          </div>
        </section>
      </main>
    </div>
    <StudioBurgerDrawer
      :open="isNavOpen"
      page-title="Pengaturan Studio"
      page-subtitle="Profil, keamanan 2FA, perangkat audio, dan privasi."
      @close="isNavOpen = false"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { api, getStoredUser, setStoredUser } from '../api/client';
import StudioBurgerDrawer from '../components/StudioBurgerDrawer.vue';
import UserAvatar from '../components/UserAvatar.vue';

const router = useRouter();
const isNavOpen = ref(false);

const isSaving = ref(false);
const isDirty = ref(false);
const avatarBusy = ref(false);
const pwdBusy = ref(false);
const activeSection = ref('profil');
const avatarInputRef = ref(null);

const toast = reactive({ message: '', isError: false });
const userMeta = reactive({ id: null, email: '', tier: 'free', role: 'SINGER' });
const storageStats = reactive({ used: 0, quota: 100 * 1024 * 1024 });
const activeSessionsCount = ref(1);
const invoices = ref([]);

const form = reactive({
  name: '',
  username: '',
  institution: '',
  bio: '',
  voice_type: 'Tenore Lirico',
  avatar_url: null,
  tuning_standard_hz: 440,
  input_device_label: '',
  output_device_label: '',
  preferred_sample_rate: 48000,
  preferred_buffer_size: 128,
  daily_goal_minutes: 30,
  reminder_time: '19:00',
  is_public_profile: true,
  share_activity_feed: true,
  anonymous_pitch_telemetry: true,
});

const pwdForm = reactive({ current: '', next: '' });

const totpEnabled = ref(false);
const totpSetup = reactive({ secret: '', otpauth_url: '' });
const totpVerifyCode = ref('');
const totpDisableCode = ref('');
const showDisable2FA = ref(false);
const backupCodes = ref([]);

const audioInputs = ref([]);
const audioOutputs = ref([]);

const navItems = [
  { id: 'profil', label: 'Profil' },
  { id: 'keamanan', label: 'Keamanan' },
  { id: 'audio', label: 'Perangkat Audio' },
  { id: 'target', label: 'Target Latihan' },
  { id: 'privasi', label: 'Privasi' },
  { id: 'tagihan', label: 'Langganan dan Tagihan' },
];

const privacySwitches = [
  { key: 'is_public_profile', title: 'Profil Publik', desc: 'Izinkan mentor dan rekan vokal melihat profil serta pencapaian Anda melalui tautan /p/handle.' },
  { key: 'share_activity_feed', title: 'Aktivitas Latihan Terbuka', desc: 'Tampilkan peta aktivitas latihan harian pada halaman profil publik Anda.' },
  { key: 'anonymous_pitch_telemetry', title: 'Data Pitch Anonim', desc: 'Izinkan telemetri akurasi pitch dianonimkan untuk peningkatan kalibrasi kurikulum AI.' },
];

const initials = computed(() => {
  const parts = (form.name || 'VS').trim().split(/\s+/);
  return parts.slice(0, 2).map((p) => p[0]?.toUpperCase() || '').join('') || 'VS';
});

const saveStatusLabel = computed(() => {
  if (isSaving.value) return 'Menyimpan...';
  return isDirty.value ? 'Perubahan Belum Disimpan' : 'Tersimpan Otomatis';
});

const computedLatencyMs = computed(() => {
  const sr = Number(form.preferred_sample_rate) || 48000;
  const buf = Number(form.preferred_buffer_size) || 128;
  return ((buf / sr) * 1000).toFixed(1);
});

const storagePct = computed(() => {
  if (!storageStats.quota) return 0;
  return Math.min(100, Math.round((storageStats.used / storageStats.quota) * 100));
});

function showToast(msg, isError = false) {
  toast.message = msg;
  toast.isError = isError;
}

function markDirty() {
  isDirty.value = true;
}

function formatBytes(bytes) {
  const b = Number(bytes) || 0;
  if (b < 1024) return `${b} B`;
  if (b < 1024 * 1024) return `${(b / 1024).toFixed(1)} KB`;
  if (b < 1024 * 1024 * 1024) return `${(b / (1024 * 1024)).toFixed(1)} MB`;
  return `${(b / (1024 * 1024 * 1024)).toFixed(1)} GB`;
}

function formatInvoiceDate(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  return d.toLocaleDateString('id-ID', { day: '2-digit', month: 'short', year: 'numeric' });
}

function scrollToSection(id) {
  activeSection.value = id;
  const el = document.getElementById(id);
  if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

async function enumerateHardwareDevices() {
  try {
    if (!navigator.mediaDevices?.enumerateDevices) return;
    const devices = await navigator.mediaDevices.enumerateDevices();
    audioInputs.value = devices.filter((d) => d.kind === 'audioinput' && d.label).map((d) => d.label);
    audioOutputs.value = devices.filter((d) => d.kind === 'audiooutput' && d.label).map((d) => d.label);
  } catch {}
}

async function requestMicPermissionAndList() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((t) => t.stop());
    await enumerateHardwareDevices();
    showToast('Perangkat audio sistem berhasil dideteksi.');
  } catch (err) {
    showToast('Izin mikrofon diperlukan oleh browser untuk membaca nama perangkat audio.', true);
  }
}

async function loadSettingsData() {
  try {
    const [profData, invList] = await Promise.all([
      api.getProfile(),
      api.getInvoices().catch(() => []),
    ]);

    if (profData.user) {
      userMeta.id = profData.user.id;
      userMeta.email = profData.user.email || '';
      userMeta.tier = profData.user.tier || 'free';
      userMeta.role = profData.user.role || 'SINGER';
      form.name = profData.user.name || '';
    }
    if (profData.profile) {
      const p = profData.profile;
      form.username = p.username || '';
      form.institution = p.institution || '';
      form.bio = p.bio || '';
      form.voice_type = p.voice_type || '';
      form.avatar_url = p.avatar_url || null;
      form.tuning_standard_hz = p.tuning_standard_hz || 440;
      form.input_device_label = p.input_device_label || '';
      form.output_device_label = p.output_device_label || '';
      form.preferred_sample_rate = p.preferred_sample_rate || 48000;
      form.preferred_buffer_size = p.preferred_buffer_size || 128;
      form.daily_goal_minutes = p.daily_goal_minutes || 30;
      form.reminder_time = p.reminder_time || '19:00';
      form.is_public_profile = Boolean(p.is_public_profile);
      form.share_activity_feed = Boolean(p.share_activity_feed);
      form.anonymous_pitch_telemetry = Boolean(p.anonymous_pitch_telemetry);
      totpEnabled.value = Boolean(p.totp_enabled);
    }
    if (profData.stats) {
      storageStats.used = profData.stats.cloud_storage_bytes || 0;
      storageStats.quota = profData.stats.cloud_storage_quota_bytes || 100 * 1024 * 1024;
      activeSessionsCount.value = profData.stats.active_sessions_count || 1;
    }
    invoices.value = Array.isArray(invList) ? invList : [];
    isDirty.value = false;
  } catch (err) {
    showToast(err.message || 'Gagal memuat pengaturan studio.', true);
  }
}

async function saveAllSettings() {
  isSaving.value = true;
  try {
    const res = await api.updateProfile({ ...form });
    if (res?.profile?.username) form.username = res.profile.username;
    isDirty.value = false;
    showToast('Semua perubahan pengaturan studio telah disimpan.');
  } catch (err) {
    showToast(err.message || 'Gagal menyimpan perubahan.', true);
  } finally {
    isSaving.value = false;
  }
}

async function togglePrivacySwitch(key) {
  form[key] = !form[key];
  await saveAllSettings();
}

async function compressAvatarFile(file, maxSize = 512) {
  try {
    if (!file.type?.startsWith('image/')) return file;
    const imgUrl = URL.createObjectURL(file);
    try {
      const img = await new Promise((resolve, reject) => {
        const el = new Image();
        el.onload = () => resolve(el);
        el.onerror = reject;
        el.src = imgUrl;
      });
      const maxDim = Math.max(img.naturalWidth || img.width, img.naturalHeight || img.height);
      if (maxDim <= maxSize && file.size <= 180 * 1024) {
        return file;
      }
      const scale = maxDim > maxSize ? maxSize / maxDim : 1;
      const targetW = Math.max(1, Math.round((img.naturalWidth || img.width) * scale));
      const targetH = Math.max(1, Math.round((img.naturalHeight || img.height) * scale));
      const canvas = document.createElement('canvas');
      canvas.width = targetW;
      canvas.height = targetH;
      const ctx = canvas.getContext('2d');
      if (!ctx) return file;
      ctx.drawImage(img, 0, 0, targetW, targetH);
      const outType = file.type === 'image/png' ? 'image/webp' : 'image/jpeg';
      const blob = await new Promise((resolve) => canvas.toBlob(resolve, outType, 0.86));
      if (!blob || blob.size >= file.size) return file;
      const ext = outType === 'image/webp' ? 'webp' : 'jpg';
      return new File([blob], `avatar.${ext}`, { type: outType });
    } finally {
      URL.revokeObjectURL(imgUrl);
    }
  } catch {
    return file;
  }
}

async function handleAvatarUpload(e) {
  const file = e.target.files?.[0];
  if (!file) return;
  avatarBusy.value = true;
  try {
    const preparedFile = await compressAvatarFile(file);
    const res = await api.uploadAvatar(preparedFile);
    form.avatar_url = res.avatar_url;
    const u = getStoredUser() || {};
    setStoredUser({ ...u, avatar_url: res.avatar_url });
    window.dispatchEvent(new Event('auth-change'));
    showToast('Foto profil berhasil diperbarui.');
  } catch (err) {
    showToast(err.message || 'Gagal mengunggah foto.', true);
  } finally {
    avatarBusy.value = false;
    e.target.value = '';
  }
}

async function handleAvatarDelete() {
  avatarBusy.value = true;
  try {
    await api.deleteAvatar();
    form.avatar_url = null;
    const u = getStoredUser() || {};
    setStoredUser({ ...u, avatar_url: null });
    window.dispatchEvent(new Event('auth-change'));
    showToast('Foto profil dihapus.');
  } catch (err) {
    showToast(err.message || 'Gagal menghapus foto.', true);
  } finally {
    avatarBusy.value = false;
  }
}

async function handleChangePassword() {
  if (!pwdForm.current || pwdForm.next.length < 8) {
    showToast('Masukkan sandi saat ini dan sandi baru minimal 8 karakter.', true);
    return;
  }
  pwdBusy.value = true;
  try {
    const res = await api.changePassword(pwdForm.current, pwdForm.next);
    pwdForm.current = '';
    pwdForm.next = '';
    showToast(res.message || 'Kata sandi berhasil diperbarui.');
  } catch (err) {
    showToast(err.message || 'Gagal memperbarui kata sandi.', true);
  } finally {
    pwdBusy.value = false;
  }
}

async function startSetup2FA() {
  try {
    const res = await api.setup2FA();
    totpSetup.secret = res.secret;
    totpSetup.otpauth_url = res.otpauth_url;
    totpVerifyCode.value = '';
  } catch (err) {
    showToast(err.message || 'Gagal memulai konfigurasi 2FA.', true);
  }
}

async function confirmVerify2FA() {
  try {
    const res = await api.verify2FA(totpVerifyCode.value.trim());
    totpEnabled.value = true;
    totpSetup.secret = '';
    totpSetup.otpauth_url = '';
    backupCodes.value = res.backup_codes || [];
    showToast('Autentikasi Dua Faktor (2FA) berhasil diaktifkan.');
  } catch (err) {
    showToast(err.message || 'Kode 2FA tidak valid.', true);
  }
}

async function confirmDisable2FA() {
  try {
    await api.disable2FA(totpDisableCode.value.trim());
    totpEnabled.value = false;
    showDisable2FA.value = false;
    totpDisableCode.value = '';
    backupCodes.value = [];
    showToast('Autentikasi Dua Faktor (2FA) telah dinonaktifkan.');
  } catch (err) {
    showToast(err.message || 'Gagal menonaktifkan 2FA.', true);
  }
}

async function loadBackupCodes(regenerate = false) {
  try {
    const res = await api.getBackupCodes(regenerate);
    backupCodes.value = res.backup_codes || [];
    if (regenerate) showToast('Kode cadangan baru berhasil dibuat.');
  } catch (err) {
    showToast(err.message || 'Gagal memuat kode cadangan.', true);
  }
}

async function handleRevokeOtherSessions() {
  try {
    const res = await api.revokeOtherSessions();
    activeSessionsCount.value = 1;
    showToast(res.message || 'Semua sesi perangkat lain telah dicabut.');
  } catch (err) {
    showToast(err.message || 'Gagal mencabut sesi lain.', true);
  }
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
    showToast('Secret key disalin ke clipboard.');
  } catch {}
}

async function handleLogout() {
  await api.logout();
  window.dispatchEvent(new Event('auth-change'));
  router.push('/login');
}

onMounted(() => {
  loadSettingsData();
  enumerateHardwareDevices();
});
</script>
