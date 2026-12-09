<template>
  <!-- ====================================================================== -->
  <!-- MODAL 1: DETAIL PENGGUNA & PENYESUAIAN TIER (Screen 10)               -->
  <!-- ====================================================================== -->
  <Teleport to="body">
    <div
      v-if="showTierModal"
      class="fixed inset-0 z-[90] flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 font-['Poppins']"
      @click.self="$emit('close-tier')"
    >
      <div
        data-testid="admin-tier-modal"
        class="w-full max-w-[640px] max-h-[92vh] overflow-y-auto bg-[#111110] border border-[#282824] rounded-[12px] p-5 sm:p-6 shadow-2xl space-y-4 text-xs"
      >
        <!-- Header -->
        <div class="flex items-center justify-between border-b border-[#262622] pb-3.5 gap-3">
          <div class="flex items-center gap-2 flex-wrap">
            <h3 class="text-[14px] font-bold text-white">Detail Pengguna dan Penyesuaian Paket</h3>
            <span v-if="activeUser" class="px-2 py-0.5 rounded-[4px] bg-[#191917] border border-[#282824] text-[10px] tabular-nums text-[#C4C7BA]">
              {{ activeUser.id }}
            </span>
          </div>
          <button
            type="button"
            aria-label="Tutup modal"
            @click="$emit('close-tier')"
            class="w-7 h-7 rounded-[6px] bg-[#0D0D0C] border border-[#282824] hover:border-[#D5FF40]/60 text-[#8E8E93] hover:text-white flex items-center justify-center cursor-pointer transition-colors"
          >
            <span class="material-symbols-rounded text-[16px]">close</span>
          </button>
        </div>

        <!-- Optional User Selector when opened from toolbar -->
        <div v-if="allowUserSwitch && allUsers.length > 0" class="space-y-1.5">
          <label class="text-[11px] font-medium text-[#A1A1AA]">
            Pilih Akun Vokalis Target
          </label>
          <select
            :value="activeUser?.raw_id"
            @change="onSelectUser($event.target.value)"
            class="w-full h-9 bg-[#0D0D0C] border border-[#282824] rounded-[8px] px-3 text-xs text-white focus:outline-none focus:border-[#D5FF40]"
          >
            <option v-for="u in allUsers" :key="u.raw_id" :value="u.raw_id">
              {{ u.id }} - {{ u.name }} ({{ u.email }}) [{{ u.tier }}]
            </option>
          </select>
        </div>

        <!-- User Dossier -->
        <div v-if="activeUser" class="rounded-[10px] bg-[#0D0D0C] border border-[#262622] p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div class="flex items-center gap-3 min-w-0">
            <div class="w-10 h-10 rounded-[8px] bg-[#1A2204] border border-[#3E520A] flex items-center justify-center text-xs font-bold text-[#D5FF40] shrink-0">
              {{ userInitials(activeUser.name) }}
            </div>
            <div class="min-w-0">
              <div class="text-[13.5px] font-semibold text-white truncate">{{ activeUser.name }}</div>
              <div class="text-[11px] text-[#8E8E93] flex flex-wrap items-center gap-x-2.5 gap-y-0.5">
                <span class="truncate">{{ activeUser.email }}</span>
                <span class="text-[#6E6E73]">Terdaftar {{ activeUser.joined }}</span>
              </div>
              <div class="text-[11px] text-[#C4C7BA] truncate">
                Fach: {{ activeUser.fach }} ({{ activeUser.pitch_stability }} In-Tune)
              </div>
            </div>
          </div>

          <div class="sm:text-right shrink-0 space-y-1">
            <span
              class="inline-block px-2.5 py-0.5 rounded-[5px] text-[10.5px] font-semibold border"
              :class="activeUser.raw_tier === 'premium'
                ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]'
                : (activeUser.raw_tier === 'pro'
                  ? 'bg-[#0F2438] border-[#1D4E89] text-[#38BDF8]'
                  : 'bg-[#191917] border-[#282824] text-[#C4C7BA]')"
            >
              Tier Saat Ini: {{ activeUser.tier }}
            </span>
            <div class="text-[10.5px] text-[#A1A1AA]">
              {{ activeUser.tier_expires_label }}
            </div>
          </div>
        </div>

        <!-- Tier Cards -->
        <div class="space-y-2">
          <div class="text-[11px] font-medium text-[#A1A1AA]">
            Pilih Tier Target Penyesuaian Manual
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            <button
              v-for="card in tierCards"
              :key="card.id"
              type="button"
              @click="selectedTier = card.id"
              class="rounded-[10px] p-3 text-left border transition-colors cursor-pointer flex flex-col justify-between gap-2"
              :class="selectedTier === card.id
                ? 'bg-[#1A2204]/70 border-[#D5FF40]'
                : 'bg-[#0D0D0C] border-[#262622] hover:border-[#3E520A]'"
            >
              <div class="flex items-center justify-between gap-1.5">
                <span class="text-[12.5px] font-semibold text-white">{{ card.title }}</span>
                <span
                  class="px-1.5 py-0.5 rounded-[4px] text-[9.5px] font-semibold"
                  :class="activeUser?.raw_tier === card.id
                    ? 'bg-[#1F2605] text-[#D5FF40]'
                    : 'bg-[#191917] text-[#8E8E93]'"
                >
                  {{ activeUser?.raw_tier === card.id ? 'Aktif' : card.tag }}
                </span>
              </div>
              <div>
                <div class="text-[13px] font-bold text-white tabular-nums">{{ card.price }}</div>
                <div class="text-[10.5px] text-[#8E8E93] mt-0.5 leading-snug">{{ card.desc }}</div>
              </div>
              <div
                class="text-[10.5px] font-semibold"
                :class="selectedTier === card.id ? 'text-[#D5FF40]' : 'text-[#A1A1AA]'"
              >
                {{ selectedTier === card.id ? 'Tier Terpilih' : 'Pilih' }}
              </div>
            </button>
          </div>
        </div>

        <!-- Duration Mode -->
        <div class="space-y-2">
          <div class="text-[11px] font-medium text-[#A1A1AA]">
            Durasi Penambahan Masa Aktif
          </div>
          <div class="grid grid-cols-2 sm:grid-cols-4 gap-2">
            <button
              v-for="dur in durationOptions"
              :key="dur.id"
              type="button"
              :disabled="selectedTier === 'free'"
              @click="selectedDuration = dur.id"
              class="h-8 rounded-[7px] border text-[11px] font-medium transition-colors cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
              :class="selectedDuration === dur.id && selectedTier !== 'free'
                ? 'bg-[#1A2204] border-[#D5FF40] text-[#D5FF40] font-semibold'
                : 'bg-[#0D0D0C] border-[#262622] text-[#C4C7BA] hover:border-[#3E520A]'"
            >
              {{ dur.label }}
            </button>
          </div>
        </div>

        <!-- Audit Memo -->
        <div class="space-y-1.5">
          <label class="text-[11px] font-medium text-[#A1A1AA]">
            Catatan Alasan Penyesuaian (Wajib Diisi)
          </label>
          <textarea
            v-model="tierReason"
            rows="2"
            placeholder="Contoh: Penerima beasiswa talenta vokal - pengujian analisis resonansi"
            class="w-full rounded-[8px] bg-[#0D0D0C] border border-[#282824] px-3 py-2 text-xs text-white placeholder-[#6E7179] focus:outline-none focus:border-[#D5FF40]"
          ></textarea>
          <div class="text-[10.5px] text-[#A1A1AA]">
            Tercatat permanen dalam riwayat audit atas nama {{ adminName }}.
          </div>
        </div>

        <div v-if="tierModalError" class="px-3 py-2 rounded-[6px] bg-[#240A0A] border border-[#4D1414] text-[#EF4444] text-[11px]">
          {{ tierModalError }}
        </div>

        <!-- Footer -->
        <div class="pt-3 border-t border-[#262622] flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-2.5">
          <button
            v-if="activeUser"
            type="button"
            :disabled="submittingTier"
            @click="handleToggleSuspend"
            class="h-9 px-3.5 rounded-[8px] border text-xs font-semibold flex items-center justify-center gap-2 cursor-pointer transition-colors disabled:opacity-50"
            :class="activeUser.is_suspended
              ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40] hover:bg-[#D5FF40] hover:text-[#0F0F0F]'
              : 'bg-[#240A0A] border-[#4D1414] text-[#EF4444] hover:bg-[#EF4444] hover:text-white'"
          >
            <span class="material-symbols-rounded text-[16px]">block</span>
            {{ activeUser.is_suspended ? 'Aktifkan Kembali Akun' : 'Tangguhkan Akun' }}
          </button>

          <div class="flex items-center justify-end gap-2">
            <button
              type="button"
              @click="$emit('close-tier')"
              class="h-9 px-3.5 rounded-[8px] bg-[#0D0D0C] border border-[#282824] hover:border-[#3E520A] text-xs text-[#C4C7BA] hover:text-white cursor-pointer"
            >
              Batal
            </button>
            <button
              type="button"
              data-testid="save-tier-btn"
              :disabled="submittingTier || !tierReason.trim() || !activeUser"
              @click="handleSaveTier"
              class="h-9 px-4 rounded-[8px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#0F0F0F] text-xs font-semibold flex items-center gap-2 cursor-pointer disabled:opacity-45 disabled:cursor-not-allowed transition-colors"
            >
              <span>{{ submittingTier ? 'Menyimpan...' : 'Simpan dan Terapkan Paket' }}</span>
              <span class="material-symbols-rounded text-[16px]">check</span>
            </button>
          </div>
        </div>
      </div>
    </div>
  </Teleport>

  <!-- ====================================================================== -->
  <!-- MODAL 2: KONFIGURASI PARAMETER SISTEM GLOBAL (Screen 12)               -->
  <!-- ====================================================================== -->
  <Teleport to="body">
    <div
      v-if="showConfigModal"
      class="fixed inset-0 z-[90] flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 font-['Poppins']"
      @click.self="$emit('close-config')"
    >
      <div
        data-testid="admin-config-modal"
        class="w-full max-w-[660px] max-h-[92vh] overflow-y-auto bg-[#111110] border border-[#282824] rounded-[12px] p-5 sm:p-6 shadow-2xl space-y-4 text-xs"
      >
        <!-- Header -->
        <div class="flex items-center justify-between border-b border-[#262622] pb-3.5 gap-3">
          <div class="flex items-center gap-2 flex-wrap">
            <h3 class="text-[14px] font-bold text-white">Konfigurasi Parameter Sistem dan Mesin AI</h3>
            <span class="px-2 py-0.5 rounded-[4px] bg-[#191917] border border-[#282824] text-[10px] font-medium text-[#C4C7BA]">
              DSP Core v2.4
            </span>
          </div>
          <button
            type="button"
            aria-label="Tutup konfigurasi"
            @click="$emit('close-config')"
            class="w-7 h-7 rounded-[6px] bg-[#0D0D0C] border border-[#282824] hover:border-[#D5FF40]/60 text-[#8E8E93] hover:text-white flex items-center justify-center cursor-pointer transition-colors"
          >
            <span class="material-symbols-rounded text-[16px]">close</span>
          </button>
        </div>

        <!-- Section 1: Visual Pitch Tolerance Reticle -->
        <div class="space-y-2.5">
          <div class="flex items-center justify-between gap-2 flex-wrap">
            <span class="text-[11px] font-medium text-[#A1A1AA]">
              Ambang Batas Toleransi Pitch (Pitch Tolerance Window)
            </span>
            <span class="px-2.5 py-0.5 rounded-[5px] bg-[#1A2204] border border-[#3E520A] text-[10.5px] font-semibold text-[#D5FF40]">
              Aktif: ±{{ localCfg.pitch_tolerance_cents }} Cents ({{ toleranceLabel }})
            </span>
          </div>
          <p class="text-[11px] text-[#C4C7BA]">
            Rentang deviasi F0 yang dihitung akurat (In-Tune) dalam evaluasi skor vokal.
          </p>

          <!-- Reticle Box -->
          <div class="rounded-[10px] bg-[#0D0D0C] border border-[#262622] p-3 space-y-2">
            <div class="flex items-center justify-between text-[10.5px] text-[#8E8E93]">
              <span>-35 Cents (Flat)</span>
              <span class="text-white font-medium">0 Cents (Pitch Sempurna)</span>
              <span>+35 Cents (Sharp)</span>
            </div>

            <div class="relative h-8 rounded-[6px] bg-[#191917] border border-[#282824] overflow-hidden flex items-center justify-center">
              <!-- Proportional In-Tune Band -->
              <div
                class="h-full bg-[#1F2605] border-x border-[#D5FF40]/70 flex items-center justify-between px-2 transition-[width,left,transform,background-color,border-color] duration-150"
                :style="{ width: `${reticleWidthPct}%` }"
              >
                <span class="text-[10px] font-mono tabular-nums text-[#D5FF40]">-{{ localCfg.pitch_tolerance_cents }}</span>
                <span class="text-[10px] font-semibold text-[#D5FF40] truncate px-1">
                  Zona in-tune resmi (<span class="font-mono tabular-nums">±{{ localCfg.pitch_tolerance_cents }}</span> cents)
                </span>
                <span class="text-[10px] font-mono tabular-nums text-[#D5FF40]">+{{ localCfg.pitch_tolerance_cents }}</span>
              </div>
              <!-- Center 0-cent hairline -->
              <div class="absolute inset-y-0 left-1/2 w-[1px] bg-[#D5FF40]/40 pointer-events-none"></div>
            </div>

            <input
              v-model.number="localCfg.pitch_tolerance_cents"
              type="range"
              min="5"
              max="35"
              step="5"
              class="w-full accent-[#D5FF40] cursor-pointer"
            />
            <div class="text-[10px] text-[#A1A1AA] text-center">
              Skala logaritmik 100 cents per semitone dengan presisi floating point 64-bit
            </div>
          </div>

          <!-- 3 Presets -->
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <button
              v-for="preset in tolerancePresets"
              :key="preset.cents"
              type="button"
              @click="localCfg.pitch_tolerance_cents = preset.cents"
              class="rounded-[8px] px-3 py-2 text-left border transition-colors cursor-pointer"
              :class="localCfg.pitch_tolerance_cents === preset.cents
                ? 'bg-[#1A2204]/70 border-[#D5FF40]'
                : 'bg-[#0D0D0C] border-[#262622] hover:border-[#3E520A]'"
            >
              <div class="flex items-center justify-between gap-1">
                <span class="text-[11.5px] font-semibold text-white">{{ preset.title }}</span>
                <span
                  v-if="localCfg.pitch_tolerance_cents === preset.cents"
                  class="px-1.5 py-0.5 rounded-[4px] bg-[#1F2605] text-[#D5FF40] text-[9px] font-semibold"
                >
                  Aktif
                </span>
              </div>
              <div class="text-[10px] text-[#8E8E93] mt-0.5">{{ preset.desc }}</div>
            </button>
          </div>
        </div>

        <!-- Section 2: Free Tier Quotas -->
        <div class="space-y-2">
          <div class="text-[11px] font-medium text-[#A1A1AA]">
            Batasan Penggunaan dan Kuota Paket Free
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
            <!-- Duration Stepper -->
            <div class="rounded-[10px] bg-[#0D0D0C] border border-[#262622] p-3 space-y-2">
              <div class="flex items-center justify-between gap-2">
                <span class="text-[11.5px] font-medium text-[#C4C7BA]">Maksimal Durasi Lagu Free</span>
                <span class="px-2 py-0.5 rounded-[4px] bg-[#191917] text-[10px] text-[#D5FF40]">
                  <span class="font-mono tabular-nums">{{ (localCfg.free_tier_duration_limit / 60).toFixed(1) }}</span> menit
                </span>
              </div>
              <div class="flex items-center justify-between gap-2">
                <button
                  type="button"
                  @click="adjustDuration(-30)"
                  class="w-8 h-8 rounded-[6px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40] text-white font-semibold cursor-pointer"
                >
                  -
                </button>
                <span class="text-[13px] font-bold text-white tabular-nums">
                  {{ localCfg.free_tier_duration_limit }} Detik
                </span>
                <button
                  type="button"
                  @click="adjustDuration(30)"
                  class="w-8 h-8 rounded-[6px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40] text-white font-semibold cursor-pointer"
                >
                  +
                </button>
              </div>
            </div>

            <!-- Daily Drills Stepper -->
            <div class="rounded-[10px] bg-[#0D0D0C] border border-[#262622] p-3 space-y-2">
              <div class="flex items-center justify-between gap-2">
                <span class="text-[11.5px] font-medium text-[#C4C7BA]">Kuota Latihan Vokal Harian Free</span>
                <span class="px-2 py-0.5 rounded-[4px] bg-[#191917] text-[10px] text-[#D5FF40]">
                  <span class="font-mono tabular-nums">{{ localCfg.free_tier_daily_drills }}</span> sesi / hari
                </span>
              </div>
              <div class="flex items-center justify-between gap-2">
                <button
                  type="button"
                  @click="adjustDailyDrills(-1)"
                  class="w-8 h-8 rounded-[6px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40] text-white font-semibold cursor-pointer"
                >
                  -
                </button>
                <span class="text-[13px] font-bold text-white tabular-nums">
                  {{ localCfg.free_tier_daily_drills }} Sesi Evaluasi AI / Hari
                </span>
                <button
                  type="button"
                  @click="adjustDailyDrills(1)"
                  class="w-8 h-8 rounded-[6px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40] text-white font-semibold cursor-pointer"
                >
                  +
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- Section 3: DSP Compute Parameters -->
        <div class="space-y-2">
          <div class="text-[11px] font-medium text-[#A1A1AA]">
            Parameter Komputasi dan Algoritma Audio
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-2">
            <div class="rounded-[8px] bg-[#0D0D0C] border border-[#262622] p-2.5 space-y-1">
              <div class="text-[10px] text-[#8E8E93]">Algoritma Utama</div>
              <select
                v-model="localCfg.dsp_algorithm"
                class="w-full bg-[#191917] border border-[#282824] rounded-[6px] px-2 py-1 text-[11.5px] font-semibold text-white focus:outline-none focus:border-[#D5FF40]"
              >
                <option value="YIN_v2.4">YIN Autocorrelation v2.4</option>
                <option value="CREPE_PITCH">CREPE Neural Pitch</option>
              </select>
              <div class="text-[10px] text-[#D5FF40]">Hot-Reload Aktif</div>
            </div>

            <div class="rounded-[8px] bg-[#0D0D0C] border border-[#262622] p-2.5 space-y-1">
              <div class="text-[10px] text-[#8E8E93]">Window Size FFT</div>
              <select
                v-model.number="localCfg.fft_window_size"
                class="w-full bg-[#191917] border border-[#282824] rounded-[6px] px-2 py-1 text-[11.5px] font-semibold text-white focus:outline-none focus:border-[#D5FF40]"
              >
                <option :value="1024">1024 Samples</option>
                <option :value="2048">2048 Samples</option>
                <option :value="4096">4096 Samples</option>
              </select>
              <div class="text-[10px] text-[#8E8E93]">
                Resolusi Pitch {{ (48000 / localCfg.fft_window_size).toFixed(1) }} Hz
              </div>
            </div>

            <div class="rounded-[8px] bg-[#0D0D0C] border border-[#262622] p-2.5 space-y-1">
              <div class="text-[10px] text-[#8E8E93]">Hop Size Resonansi</div>
              <select
                v-model.number="localCfg.hop_size"
                class="w-full bg-[#191917] border border-[#282824] rounded-[6px] px-2 py-1 text-[11.5px] font-semibold text-white focus:outline-none focus:border-[#D5FF40]"
              >
                <option :value="256">256 Samples</option>
                <option :value="512">512 Samples</option>
                <option :value="1024">1024 Samples</option>
              </select>
              <div class="text-[10px] text-[#8E8E93]">
                Frame Step ~{{ ((localCfg.hop_size / 48000) * 1000).toFixed(1) }} ms
              </div>
            </div>
          </div>
        </div>

        <!-- Audit Reason -->
        <div class="space-y-1.5">
          <label class="text-[11px] font-medium text-[#A1A1AA]">
            Catatan Alasan Perubahan (Wajib Diisi)
          </label>
          <textarea
            v-model="configReason"
            rows="2"
            placeholder="Contoh: Penyesuaian ambang batas toleransi evaluasi ujian konservatori..."
            class="w-full rounded-[8px] bg-[#0D0D0C] border border-[#282824] px-3 py-2 text-xs text-white placeholder-[#6E7179] focus:outline-none focus:border-[#D5FF40]"
          ></textarea>
        </div>

        <div v-if="configModalError" class="px-3 py-2 rounded-[6px] bg-[#240A0A] border border-[#4D1414] text-[#EF4444] text-[11px]">
          {{ configModalError }}
        </div>

        <!-- Footer -->
        <div class="pt-3 border-t border-[#262622] flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-2.5">
          <button
            type="button"
            :disabled="submittingConfig"
            @click="handleResetConfig"
            class="h-9 px-3.5 rounded-[8px] bg-[#0D0D0C] border border-[#282824] hover:border-[#D5FF40]/60 text-xs font-medium text-white flex items-center justify-center gap-2 cursor-pointer transition-colors disabled:opacity-50"
          >
            <span class="material-symbols-rounded text-[16px]">restart_alt</span>
            Reset ke Standar Pabrik
          </button>

          <button
            type="button"
            data-testid="save-config-btn"
            :disabled="submittingConfig || !configReason.trim()"
            @click="handleSaveConfig"
            class="h-9 px-4 rounded-[8px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#0F0F0F] text-xs font-semibold flex items-center justify-center gap-2 cursor-pointer disabled:opacity-45 disabled:cursor-not-allowed transition-colors"
          >
            <span>{{ submittingConfig ? 'Menerapkan...' : 'Terapkan Konfigurasi Global' }}</span>
            <span class="material-symbols-rounded text-[16px]">check</span>
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue';
import { api } from '../api/client';

const props = defineProps({
  showTierModal: { type: Boolean, default: false },
  showConfigModal: { type: Boolean, default: false },
  selectedUser: { type: Object, default: null },
  allUsers: { type: Array, default: () => [] },
  allowUserSwitch: { type: Boolean, default: false },
  configData: { type: Object, default: () => ({}) },
  adminName: { type: String, default: 'Superadmin Konservatori' },
});

const emit = defineEmits(['close-tier', 'close-config', 'tier-updated', 'config-updated', 'switch-user']);

const activeUser = computed(() => props.selectedUser || props.allUsers[0] || null);
const selectedTier = ref('pro');
const selectedDuration = ref('30d');
const tierReason = ref('');
const tierModalError = ref('');
const submittingTier = ref(false);

const localCfg = reactive({
  pitch_tolerance_cents: 20,
  free_tier_duration_limit: 180,
  free_tier_daily_drills: 5,
  fft_window_size: 2048,
  hop_size: 512,
  dsp_algorithm: 'YIN_v2.4',
});
const configReason = ref('');
const configModalError = ref('');
const submittingConfig = ref(false);

const tierCards = [
  { id: 'free', title: 'Tier Free', tag: 'Bawaan', price: 'Rp 0 / bln', desc: 'Batas lagu 3 menit, 5 drill harian.' },
  { id: 'pro', title: 'Pro Vokal', tag: 'Populer', price: 'Rp 99.000 / bln', desc: 'Durasi tanpa batas, YIN DSP v2.4.' },
  { id: 'premium', title: 'Premium', tag: 'Konservatori', price: 'Rp 189.000 / bln', desc: 'Multitrack A/B + Ekspor MIDI.' },
];

const durationOptions = [
  { id: '30d', label: '+30 Hari' },
  { id: '90d', label: '+90 Hari (Kuartal)' },
  { id: '365d', label: '+1 Tahun' },
  { id: 'lifetime', label: 'Lifetime / Permanen' },
];

const tolerancePresets = [
  { cents: 10, title: 'Sangat Ketat (±10 Cents)', desc: 'Audisi Konser dan Master' },
  { cents: 20, title: 'Konservatori (±20 Cents)', desc: 'Default Pelatihan Vokal' },
  { cents: 30, title: 'Toleran Pemula (±30 Cents)', desc: 'Eksplorasi Vokal Bebas' },
];

const toleranceLabel = computed(() => {
  const c = Number(localCfg.pitch_tolerance_cents || 20);
  if (c <= 10) return 'Sangat Ketat';
  if (c <= 20) return 'Konservatori';
  return 'Toleran Pemula';
});

const reticleWidthPct = computed(() => {
  const c = Math.max(5, Math.min(35, Number(localCfg.pitch_tolerance_cents || 20)));
  return Math.round((c / 35) * 100);
});

watch(
  () => [props.showTierModal, props.selectedUser],
  () => {
    if (props.showTierModal && activeUser.value) {
      selectedTier.value = activeUser.value.raw_tier || 'pro';
      selectedDuration.value = '30d';
      tierReason.value = '';
      tierModalError.value = '';
    }
  },
  { immediate: true }
);

watch(
  () => [props.showConfigModal, props.configData],
  () => {
    if (props.showConfigModal && props.configData) {
      localCfg.pitch_tolerance_cents = Number(props.configData.pitch_tolerance_cents ?? 20);
      localCfg.free_tier_duration_limit = Number(props.configData.free_tier_duration_limit ?? 180);
      localCfg.free_tier_daily_drills = Number(props.configData.free_tier_daily_drills ?? 5);
      localCfg.fft_window_size = Number(props.configData.fft_window_size ?? 2048);
      localCfg.hop_size = Number(props.configData.hop_size ?? 512);
      localCfg.dsp_algorithm = props.configData.dsp_algorithm || 'YIN_v2.4';
      configReason.value = '';
      configModalError.value = '';
    }
  },
  { immediate: true }
);

function userInitials(name) {
  const parts = String(name || 'VS').trim().split(/\s+/);
  if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
  return String(name || 'VS').slice(0, 2).toUpperCase();
}

function onSelectUser(rawIdStr) {
  const uid = Number(rawIdStr);
  const found = props.allUsers.find((u) => u.raw_id === uid);
  if (found) emit('switch-user', found);
}

function adjustDuration(delta) {
  const next = localCfg.free_tier_duration_limit + delta;
  localCfg.free_tier_duration_limit = Math.max(30, Math.min(600, next));
}

function adjustDailyDrills(delta) {
  const next = localCfg.free_tier_daily_drills + delta;
  localCfg.free_tier_daily_drills = Math.max(1, Math.min(50, next));
}

async function handleSaveTier() {
  if (!activeUser.value || !tierReason.value.trim()) return;
  submittingTier.value = true;
  tierModalError.value = '';
  try {
    const res = await api.updateAdminUserTier(
      activeUser.value.raw_id,
      selectedTier.value,
      tierReason.value.trim(),
      selectedDuration.value
    );
    emit('tier-updated', res.message || 'Tier pengguna diperbarui.');
    emit('close-tier');
  } catch (err) {
    tierModalError.value = err.message || 'Gagal memperbarui tier pengguna.';
  } finally {
    submittingTier.value = false;
  }
}

async function handleToggleSuspend() {
  if (!activeUser.value) return;
  const targetSuspend = !activeUser.value.is_suspended;
  const reason = tierReason.value.trim() || (
    targetSuspend
      ? 'Penangguhan akses akun oleh Administrator'
      : 'Pemulihan akses akun oleh Administrator'
  );
  submittingTier.value = true;
  tierModalError.value = '';
  try {
    const res = await api.toggleAdminUserSuspension(activeUser.value.raw_id, targetSuspend, reason);
    emit('tier-updated', res.message || 'Status akun diperbarui.');
    emit('close-tier');
  } catch (err) {
    tierModalError.value = err.message || 'Gagal mengubah status akun.';
  } finally {
    submittingTier.value = false;
  }
}

async function handleSaveConfig() {
  if (!configReason.value.trim()) return;
  submittingConfig.value = true;
  configModalError.value = '';
  try {
    const res = await api.updateAdminConfig({
      pitch_tolerance_cents: localCfg.pitch_tolerance_cents,
      free_tier_duration_limit: localCfg.free_tier_duration_limit,
      free_tier_daily_drills: localCfg.free_tier_daily_drills,
      fft_window_size: localCfg.fft_window_size,
      hop_size: localCfg.hop_size,
      dsp_algorithm: localCfg.dsp_algorithm,
      reason: configReason.value.trim(),
    });
    emit('config-updated', res.message || 'Konfigurasi global diperbarui.');
    emit('close-config');
  } catch (err) {
    configModalError.value = err.message || 'Gagal menyimpan konfigurasi global.';
  } finally {
    submittingConfig.value = false;
  }
}

async function handleResetConfig() {
  submittingConfig.value = true;
  configModalError.value = '';
  try {
    const res = await api.resetAdminConfig('Reset parameter sistem ke standar pabrik Konservatori');
    emit('config-updated', res.message || 'Konfigurasi dikembalikan ke standar pabrik.');
    emit('close-config');
  } catch (err) {
    configModalError.value = err.message || 'Gagal mereset konfigurasi.';
  } finally {
    submittingConfig.value = false;
  }
}
</script>
