<template>
  <div class="report-view min-h-screen lg:h-screen lg:max-h-screen bg-[#0E0E0D] text-white font-['Poppins',sans-serif] flex flex-col p-2.5 sm:p-3 select-none overflow-y-auto lg:overflow-hidden relative selection:bg-[#D4FF40] selection:text-[#0F0F0F]">
    
    <!-- ======================================================== -->
    <!-- DOKUMEN CETAK A4 KONSERVATORI RESMI (PRINT ONLY)         -->
    <!-- ======================================================== -->
    <div class="hidden print:block fixed inset-0 bg-white text-zinc-900 p-6 font-sans z-[9999] leading-relaxed">
      <div class="border-2 border-zinc-900 p-6 rounded-lg relative min-h-[95vh] flex flex-col justify-between bg-white">
        <header class="border-b-2 border-zinc-900 pb-4 mb-4">
          <div class="flex items-start justify-between">
            <div>
              <div class="flex items-center gap-2">
                <div class="w-8 h-8 rounded bg-zinc-900 text-white flex items-center justify-center font-black text-sm">VS</div>
                <h1 class="text-2xl font-black tracking-tight text-zinc-900">VocalSense AI</h1>
              </div>
              <p class="text-xs font-sans tabular-nums text-zinc-600 mt-1">Sertifikasi Diagnostik Vokal dan Lembar Evaluasi Konservatori</p>
            </div>
            <div class="text-right">
              <span class="inline-block px-3 py-1 bg-zinc-100 border border-zinc-700 text-zinc-900 text-xs font-sans tabular-nums font-bold rounded">
                Sertifikat Evaluasi Resmi
              </span>
              <div class="text-xs font-sans tabular-nums text-zinc-700 mt-1">ID Sesi: #{{ sessionId }}</div>
              <div class="text-xs font-sans tabular-nums text-zinc-500">Waktu: {{ sessionDateFormatted }}</div>
            </div>
          </div>
        </header>

        <section class="mb-4">
          <h2 class="text-xs font-sans tabular-nums text-zinc-500 font-bold mb-2">1. Identitas Penyanyi dan Klasifikasi Vokal</h2>
          <div class="grid grid-cols-4 gap-4 p-4 bg-zinc-50 border border-zinc-200 rounded text-xs font-sans tabular-nums">
            <div>
              <span class="text-zinc-500 block text-[10px]">Nama Vokalis</span>
              <strong class="text-zinc-900 text-sm">{{ user ? user.name : 'Vokalis VocalSense' }}</strong>
            </div>
            <div>
              <span class="text-zinc-500 block text-[10px]">Klasifikasi Fach</span>
              <strong class="text-zinc-900 text-sm">{{ vocalFachDisplay }}</strong>
            </div>
            <div>
              <span class="text-zinc-500 block text-[10px]">Rentang Nada</span>
              <strong class="text-zinc-900 text-sm">{{ tessituraRangeLabel }}</strong>
            </div>
            <div>
              <span class="text-zinc-500 block text-[10px]">Durasi Sesi Audit</span>
              <strong class="text-zinc-900 text-sm">{{ formatTimePrecise(totalDuration) }}</strong>
            </div>
          </div>
        </section>

        <section class="mb-4">
          <h2 class="text-xs font-sans tabular-nums text-zinc-500 font-bold mb-2">2. Hasil Uji Bio-Akustik 5 Pilar DSP</h2>
          <div class="grid grid-cols-6 gap-2 text-center font-sans tabular-nums">
            <div class="p-3 border-2 border-zinc-900 bg-zinc-100 rounded">
              <span class="text-[10px] text-zinc-600 font-bold block">Skor Total</span>
              <span class="text-2xl font-black text-zinc-900">{{ displayedScore }}</span>
              <span class="text-[9px] text-zinc-700 font-bold block mt-0.5">{{ calmPredicateText }}</span>
            </div>
            <div class="p-3 border border-zinc-300 bg-white rounded">
              <span class="text-[10px] text-zinc-600 block">Akurasi Nada</span>
              <span class="text-lg font-bold text-zinc-900">{{ pitchAccuracy }}%</span>
              <span class="text-[9px] text-zinc-500 block mt-0.5">Standar: 80%</span>
            </div>
            <div class="p-3 border border-zinc-300 bg-white rounded">
              <span class="text-[10px] text-zinc-600 block">Stabilitas Pitch</span>
              <span class="text-lg font-bold text-zinc-900">{{ pitchStability }}%</span>
              <span class="text-[9px] text-zinc-500 block mt-0.5">Standar: 80%</span>
            </div>
            <div class="p-3 border border-zinc-300 bg-white rounded">
              <span class="text-[10px] text-zinc-600 block">Kualitas Vibrato</span>
              <span class="text-lg font-bold text-zinc-900">{{ vibratoQuality }}%</span>
              <span class="text-[9px] text-zinc-500 block mt-0.5">Standar: 75%</span>
            </div>
            <div class="p-3 border border-zinc-300 bg-white rounded">
              <span class="text-[10px] text-zinc-600 block">Kontrol Napas</span>
              <span class="text-lg font-bold text-zinc-900">{{ breathSupport }}%</span>
              <span class="text-[9px] text-zinc-500 block mt-0.5">Standar: 80%</span>
            </div>
            <div class="p-3 border border-zinc-300 bg-white rounded">
              <span class="text-[10px] text-zinc-600 block">Resonansi</span>
              <span class="text-lg font-bold text-zinc-900">{{ resonance }}%</span>
              <span class="text-[9px] text-zinc-500 block mt-0.5">Standar: 80%</span>
            </div>
          </div>
        </section>

        <section class="mb-4 flex-1">
          <h2 class="text-xs font-sans tabular-nums text-zinc-500 font-bold mb-2">3. Tabel Evaluasi Nada dan Deviasi Intonasi</h2>
          <div class="border border-zinc-300 rounded overflow-hidden">
            <table class="w-full text-xs font-sans tabular-nums text-left">
              <thead class="bg-zinc-100 border-b border-zinc-300 text-zinc-700">
                <tr>
                  <th class="py-1.5 px-3">Waktu</th>
                  <th class="py-1.5 px-3">Nada Target</th>
                  <th class="py-1.5 px-3">Deviasi Cents</th>
                  <th class="py-1.5 px-3">Keterangan Pedagogis</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-zinc-200 text-zinc-800">
                <tr v-for="(item, idx) in dynamicAnomalies" :key="idx">
                  <td class="py-1.5 px-3 font-mono">{{ item.timeDisplay }}</td>
                  <td class="py-1.5 px-3 font-bold">{{ item.note }}</td>
                  <td class="py-1.5 px-3 font-semibold" :class="item.cents < 0 ? 'text-amber-600' : 'text-red-600'">
                    {{ item.cents > 0 ? `+${item.cents}` : item.cents }} sen ({{ item.cents < 0 ? 'Flat' : 'Sharp' }})
                  </td>
                  <td class="py-1.5 px-3">{{ item.desc }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <footer class="border-t-2 border-zinc-900 pt-3 mt-auto flex items-end justify-between text-xs font-sans tabular-nums text-zinc-600">
          <div>
            <p class="text-[10px] font-bold text-zinc-800">Sistem Evaluasi Akustik Otomatis VocalSense AI</p>
            <p class="text-[9px] text-zinc-500">ID Sesi #{{ sessionId }}, Tanggal Evaluasi: {{ sessionDateFormatted }}</p>
          </div>
          <div class="text-right">
            <span class="text-[10px] font-bold text-zinc-800 block">DSP Engine: YIN CMNDF + 3-Band FFT</span>
            <span class="text-[9px] text-zinc-500">{{ isCloudVerified ? 'Tersimpan di Database Akun' : 'Pratinjau Sesi Lokal' }}</span>
          </div>
        </footer>
      </div>
    </div>

    <!-- ======================================================== -->
    <!-- 1. REPORT TOP BAR (FigCraft Exact 1:1, Studio Consistent)-->
    <!-- ======================================================== -->
    <header class="print:hidden h-[42px] bg-[#141413] border border-[#282824] rounded-[8px] px-2.5 sm:px-3.5 flex items-center justify-between gap-2 shrink-0 shadow-sm z-30">
      <!-- Top Left Nav -->
      <div class="flex items-center gap-2 sm:gap-3 min-w-0">
        <!-- Btn_Burger_Nav (w-7 h-7 matching Studio) -->
        <button
          type="button"
          class="w-7 h-7 rounded-[6px] bg-[#0A0A09] border border-[#282824] hover:border-[#3E520A] hover:text-[#D5FF40] flex items-center justify-center text-[#C4C7BA] transition-colors cursor-pointer shrink-0"
          @click="isNavOpen = !isNavOpen"
          title="Menu Navigasi"
        >
          <span class="material-symbols-rounded text-[18px]">menu</span>
        </button>

        <div class="w-[1px] h-3.5 bg-[#282824] shrink-0"></div>

        <div class="flex items-center gap-2 min-w-0">
          <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
          <span class="font-bold text-xs text-white whitespace-nowrap shrink-0">VocalSense Studio</span>
          <span class="hidden md:inline text-[#52525B] text-xs shrink-0">/</span>
          <span class="hidden md:inline text-[11px] text-[#A1A1AA] font-medium truncate">Rapor Diagnostik Bio-Akustik (Sesi #{{ sessionId || '01' }})</span>
        </div>
      </div>

      <!-- Top Right Actions Dock (Matching Studio: Status + Divider + Avatar/Login, NO Studio Rekam button) -->
      <div class="flex items-center gap-2 sm:gap-3 shrink-0">
        <!-- Status Indicator -->
        <div class="flex items-center gap-1.5 text-xs text-[#10B981] font-semibold whitespace-nowrap">
          <span class="w-1.5 h-1.5 rounded-full bg-[#10B981] shrink-0"></span>
          <span>Evaluasi Selesai</span>
        </div>

        <div class="w-[1px] h-3.5 bg-[#282824] shrink-0"></div>

        <!-- Logged in: Profile Avatar; Not Logged In: "Masuk" Button -->
        <router-link
          v-if="isLoggedIn"
          to="/profile"
          class="w-7 h-7 rounded-full bg-[#282824] border border-[#3F3F3E] hover:border-[#D5FF40] flex items-center justify-center text-[10px] font-semibold text-[#D5FF40] transition-colors cursor-pointer shadow-sm overflow-hidden"
          :title="`Profil: ${currentUserName} (${currentUserTier})`"
        >
          <img v-if="currentUserAvatar" :src="currentUserAvatar" :alt="currentUserName" class="w-full h-full object-cover rounded-full" />
          <span v-else>{{ currentUserInitials }}</span>
        </router-link>
        <router-link
          v-else
          to="/login"
          class="h-6 px-2.5 rounded-[4px] bg-[#1A2204] border border-[#3E520A] hover:border-[#D5FF40] flex items-center justify-center text-[10px] font-semibold text-[#D5FF40] transition-colors cursor-pointer"
          title="Masuk ke Akun VocalSense"
        >
          Masuk
        </router-link>
      </div>
    </header>

    <!-- ======================================================== -->
    <!-- 2. REPORT MAIN CONTENT                                   -->
    <!-- Supports 5-State Depth: Empty, Error, and Populated       -->
    <!-- ======================================================== -->

    <!-- STATE A: EMPTY STATE (Screen_Report_10_Empty_State, FigCraft Exact) -->
    <div
      v-if="!hasSessionData && !isErrorState"
      class="print:hidden flex-1 min-h-0 w-full mt-2.5 flex items-center justify-center p-4 overflow-y-auto"
    >
      <div class="w-full max-w-[870px] bg-[#141413] border border-[#282824] rounded-[12px] p-8 sm:p-11 flex flex-col gap-6 shadow-2xl">
        <!-- Hdr_Row -->
        <div class="flex items-center gap-4">
          <div class="w-12 h-12 rounded-[8px] bg-[#191917] border border-[#282824] flex items-center justify-center shrink-0">
            <span class="material-symbols-rounded text-[#D4FF40] text-[22px]">graphic_eq</span>
          </div>
          <div>
            <h2 class="text-xl font-bold text-white tracking-tight">Studio Rekam Siap Digunakan</h2>
            <p class="text-xs text-[#A1A1AA] mt-1">Belum ada rekaman sesi vokal aktif untuk dievaluasi</p>
          </div>
        </div>

        <!-- div (1px line) -->
        <div class="h-px bg-[#282824] w-full"></div>

        <!-- desc -->
        <p class="text-xs text-[#A1A1AA] leading-relaxed">
          Mulai rekam vokal minimal 5 detik di Studio Rekam. VocalSense akan menganalisis ketepatan intonasi dan kestabilan suara Anda secara otomatis.
        </p>

        <!-- F_List -->
        <div class="flex flex-col gap-2.5 text-xs text-[#D4D4D8]">
          <div class="flex items-start gap-2.5">
            <span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D4FF40] shrink-0"></span>
            <span><strong>Deteksi Nada Otomatis:</strong> Mengenali perpindahan register vokal secara langsung</span>
          </div>
          <div class="flex items-start gap-2.5">
            <span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D4FF40] shrink-0"></span>
            <span><strong>Evaluasi Presisi:</strong> Mengukur akurasi nada hingga hitungan cents yang akurat</span>
          </div>
          <div class="flex items-start gap-2.5">
            <span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D4FF40] shrink-0"></span>
            <span><strong>Rekomendasi Latihan:</strong> Materi latihan harian yang disesuaikan dengan kebutuhan vokal Anda</span>
          </div>
        </div>

        <!-- Btn_Start_Studio -->
        <div class="pt-2">
          <button
            type="button"
            class="h-10 px-5 rounded-[6px] bg-[#D4FF40] hover:bg-[#c6f030] text-[#0F0F0F] text-xs font-bold flex items-center gap-2 transition-[background-color,border-color,color,transform] active:scale-95 cursor-pointer shadow-md"
            @click="$router.push('/studio')"
          >
            <span>Mulai Rekam di Studio</span>
            <span class="material-symbols-rounded text-[14px]">arrow_forward</span>
          </button>
        </div>
      </div>
    </div>

    <!-- STATE B: ERROR STATE (Screen_Report_11_Error_TooShort, FigCraft Exact) -->
    <div
      v-else-if="isErrorState"
      class="print:hidden flex-1 min-h-0 w-full mt-2.5 flex items-center justify-center p-4 overflow-y-auto"
    >
      <div class="w-full max-w-[870px] bg-[#141413] border border-[#282824] rounded-[12px] p-8 sm:p-11 flex flex-col gap-6 shadow-2xl">
        <!-- Hdr_Row -->
        <div class="flex items-center gap-4">
          <div class="w-12 h-12 rounded-[8px] bg-[#191917] border border-[#F59E0B]/50 flex items-center justify-center shrink-0">
            <span class="material-symbols-rounded text-[#F59E0B] text-[22px]">warning</span>
          </div>
          <div>
            <h2 class="text-xl font-bold text-white tracking-tight">Durasi Rekaman Terlalu Singkat (Kurang dari 5 Detik)</h2>
            <p class="text-xs text-[#F59E0B] mt-1 font-medium">Dibutuhkan suara minimal 5 detik agar hasil evaluasi akurat</p>
          </div>
        </div>

        <!-- div (1px line) -->
        <div class="h-px bg-[#282824] w-full"></div>

        <!-- desc -->
        <p class="text-xs text-[#A1A1AA] leading-relaxed">
          Sistem membutuhkan suara kontinu minimal 5 detik untuk mengukur kestabilan intonasi dan register vokal Anda. Silakan rekam kembali dengan menahan nada stabil.
        </p>

        <!-- D_List -->
        <div class="flex flex-col gap-2.5 text-xs text-[#D4D4D8]">
          <div class="flex items-start gap-2.5">
            <span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#F59E0B] shrink-0"></span>
            <span><strong>Durasi Minimal:</strong> 5 detik bernyanyi atau latihan kontinu</span>
          </div>
          <div class="flex items-start gap-2.5">
            <span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#38BDF8] shrink-0"></span>
            <span><strong>Tips Bernyanyi:</strong> Ambil napas rileks dan tahan satu nada penuh</span>
          </div>
          <div class="flex items-start gap-2.5">
            <span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
            <span><strong>Posisi Mikrofon:</strong> Posisikan perangkat sekitar 15–20 cm dari mulut Anda</span>
          </div>
        </div>

        <!-- Acts_Row -->
        <div class="flex items-center gap-3 pt-2">
          <button
            type="button"
            class="h-10 px-5 rounded-[6px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#0F0F0F] text-xs font-bold flex items-center gap-2 transition-[background-color,border-color,color,transform] active:scale-95 cursor-pointer shadow-md"
            @click="$router.push('/studio')"
          >
            <span>Buka Studio dan Rekam Ulang</span>
            <span class="material-symbols-rounded text-[14px]">arrow_forward</span>
          </button>
        </div>
      </div>
    </div>

    <!-- STATE C: FULL POPULATED REPORT (Screen_Report_02_Full_Populated, CARDLESS ARCHITECTURE) -->
    <div
      v-else
      class="print:hidden flex-1 min-h-0 w-full mt-2.5 flex flex-col xl:flex-row gap-5 items-stretch overflow-visible xl:overflow-hidden px-1"
    >
      
      <!-- ====================================================== -->
      <!-- LEFT BIOMETRIC COLUMN (CARDLESS, 460px width)          -->
      <!-- No background, no border card, clean divider rules.    -->
      <!-- ====================================================== -->
      <aside class="w-full xl:w-[460px] flex flex-col gap-2 shrink-0 xl:overflow-y-auto xl:pr-1 select-none">
        
        <!-- 1. Score_Header (460x96px) -->
        <div class="flex flex-col gap-1 shrink-0">
          <div class="flex items-baseline justify-between">
            <div class="flex items-baseline gap-2">
              <span class="font-bold text-5xl text-[#D4FF40] tracking-tight tabular-nums leading-none">
                {{ displayedScore }}
              </span>
              <span class="text-sm font-semibold text-[#A1A1AA]">/ 100</span>
            </div>
            <div class="text-xs text-[#A1A1AA] font-medium">
              Klasifikasi: <span class="text-white font-semibold">{{ vocalFachDisplay }}</span>
            </div>
          </div>
          
          <div class="text-sm font-bold text-white mt-1">
            {{ calmPredicateText }}
          </div>
          
          <div class="text-xs text-[#A1A1AA] font-medium flex items-center gap-x-3 gap-y-1 flex-wrap">
            <span class="text-[#D4FF40] font-semibold"><span class="font-mono tabular-nums">{{ pitchAccuracy }}%</span> Nada In-Tune</span>
            <span>Durasi <span class="font-mono tabular-nums text-white">{{ formatTimePrecise(totalDuration) }}</span></span>
            <span>Rentang {{ tessituraRangeLabel }}</span>
          </div>

          <!-- Action Buttons (Relocated from Top Header to Left Column) -->
          <div class="grid grid-cols-2 gap-2 pt-2">
            <button
              type="button"
              :disabled="!hasSessionData"
              class="min-h-[32px] py-1.5 px-2.5 sm:px-3 rounded-[6px] bg-[#191917] border border-[#282824] text-[11px] sm:text-xs font-medium flex items-center justify-center gap-1.5 whitespace-nowrap transition-colors"
              :class="!hasSessionData ? 'text-[#52525B] opacity-40 cursor-not-allowed' : 'text-[#D4D4D8] hover:border-[#3E520A] hover:text-white cursor-pointer'"
              @click="hasSessionData && (showA4CertModal = true)"
              title="Buka Pratinjau Sertifikat Konservatori A4"
            >
              <span class="material-symbols-rounded text-[14px] shrink-0">print</span>
              <span>Cetak Sertifikat</span>
            </button>

            <button
              type="button"
              :disabled="!hasSessionData"
              class="min-h-[32px] py-1.5 px-2.5 sm:px-3 rounded-[6px] bg-[#191917] border border-[#282824] text-[11px] sm:text-xs font-medium flex items-center justify-center gap-1.5 whitespace-nowrap transition-colors"
              :class="!hasSessionData ? 'text-[#52525B] opacity-40 cursor-not-allowed' : 'text-[#D4D4D8] hover:border-[#3E520A] hover:text-white cursor-pointer'"
              @click="hasSessionData && (showExportModal = true)"
              title="Ekspor Data Audio, MIDI, JSON, dan CSV"
            >
              <span class="material-symbols-rounded text-[14px] shrink-0">download</span>
              <span>Ekspor Data</span>
            </button>
          </div>
        </div>

        <!-- div_1: 460x1 Divider -->
        <div class="h-px bg-[#282824] w-full shrink-0"></div>

        <!-- 2. R_Hdr + Radar_Canvas (CARDLESS: NO BOX AROUND RADAR) -->
        <div class="flex flex-col gap-1 shrink-0">
          <div class="flex items-center justify-between text-xs">
            <span class="font-bold text-white text-xs">Pemetaan Bio-Akustik 5 Pilar</span>
            <span class="text-[#A1A1AA] text-xs">Standar Konservatori 80%</span>
          </div>

          <!-- Radar_Canvas: Freely sits on canvas with ZERO outer border or background box -->
          <div
            class="h-[210px] w-full relative flex items-center justify-center select-none"
            @mouseenter="showRadarHUD = true"
            @mouseleave="showRadarHUD = false"
          >
            <!-- Dynamic SVG Radar with exact mathematical 5-pillar points -->
            <svg viewBox="0 0 460 215" class="w-full h-full block">
              <!-- 4 Concentric Regular Pentagon Rings (25%, 50%, 75%, 100%) -->
              <polygon
                points="230,89 246.2,100.7 240,119.8 220,119.8 213.8,100.7"
                fill="none" stroke="#282824" stroke-width="1"
              />
              <polygon
                points="230,72 262.3,95.5 250,133.5 210,133.5 197.7,95.5"
                fill="none" stroke="#282824" stroke-width="1"
              />
              <polygon
                points="230,55 278.5,90.2 260,147.3 200,147.3 181.5,90.2"
                fill="none" stroke="#282824" stroke-width="1"
              />
              <polygon
                points="230,38 294.7,85 270,161 190,161 165.3,85"
                fill="none" stroke="#282824" stroke-width="1"
              />

              <!-- 5 Spokes from Center (230, 106) -->
              <line x1="230" y1="106" x2="230" y2="38" stroke="#282824" stroke-width="1"/>
              <line x1="230" y1="106" x2="294.7" y2="85" stroke="#282824" stroke-width="1"/>
              <line x1="230" y1="106" x2="270" y2="161" stroke="#282824" stroke-width="1"/>
              <line x1="230" y1="106" x2="190" y2="161" stroke="#282824" stroke-width="1"/>
              <line x1="230" y1="106" x2="165.3" y2="85" stroke="#282824" stroke-width="1"/>

              <!-- 80% Benchmark Polygon (Conservatory Standard) -->
              <polygon
                points="230,51.6 281.7,89.2 262,150 198,150 178.3,89.2"
                fill="none" stroke="#52525B" stroke-width="1.2" stroke-dasharray="3 3"
              />

              <!-- Real Dynamic User Polygon from computed radarPolygonPoints -->
              <polygon
                :points="radarPolygonPoints.polygon"
                fill="#2B3714" fill-opacity="0.8" stroke="#D4FF40" stroke-width="1.8"
              />

              <!-- Real Dynamic 5 Vertex Dots (6x6) -->
              <rect
                v-for="(dot, i) in radarPolygonPoints.dots"
                :key="'v-dot-' + i"
                :x="dot.x" :y="dot.y" width="6" height="6" fill="#D4FF40" rx="1"
              />

              <!-- 5 Axis Labels with Real Pillar Values -->
              <!-- 0: Akurasi Nada (Top) -->
              <text x="230" y="16" text-anchor="middle" fill="#A1A1AA" font-size="10.5" font-weight="500">Akurasi Nada</text>
              <text x="230" y="29" text-anchor="middle" fill="#D4FF40" font-size="11" font-weight="700">{{ pitchAccuracy }}%</text>

              <!-- 1: Stabilitas Pitch (Top Right) -->
              <text x="355" y="80" text-anchor="middle" fill="#A1A1AA" font-size="10.5" font-weight="500">Stabilitas Pitch</text>
              <text x="355" y="93" text-anchor="middle" fill="#D4FF40" font-size="11" font-weight="700">{{ pitchStability }}%</text>

              <!-- 2: Kualitas Vibrato (Bottom Right) -->
              <text x="290" y="185" text-anchor="middle" fill="#A1A1AA" font-size="10.5" font-weight="500">Kualitas Vibrato</text>
              <text x="290" y="198" text-anchor="middle" fill="#D4FF40" font-size="11" font-weight="700">{{ vibratoQuality }}%</text>

              <!-- 3: Kontrol Napas (Bottom Left) -->
              <text x="170" y="185" text-anchor="middle" fill="#A1A1AA" font-size="10.5" font-weight="500">Kontrol Napas</text>
              <text x="170" y="198" text-anchor="middle" fill="#D4FF40" font-size="11" font-weight="700">{{ breathSupport }}%</text>

              <!-- 4: Resonansi (Top Left) -->
              <text x="105" y="80" text-anchor="middle" fill="#A1A1AA" font-size="10.5" font-weight="500">Resonansi</text>
              <text x="105" y="93" text-anchor="middle" fill="#D4FF40" font-size="11" font-weight="700">{{ resonance }}%</text>
            </svg>

            <!-- Radar_Hover_HUD_Popover (Screen 06 FigCraft Exact 210x148px) -->
            <transition name="fade">
              <div
                v-if="showRadarHUD"
                class="absolute bottom-2 right-2 z-20 w-[210px] bg-[#141413] border border-[#282824] rounded-[6px] p-2.5 shadow-2xl text-[10px] space-y-1.5"
              >
                <div class="font-bold text-white text-xs">Detail Pilar: Akurasi Nada</div>
                <div class="text-[#D4FF40] font-semibold text-[11px]">Skor <span class="font-mono tabular-nums">{{ pitchAccuracy }}%</span> ({{ pitchAccuracy >= 80 ? 'Memenuhi Standar' : 'Perlu Latihan' }})</div>
                <div class="h-px bg-[#282824] w-full"></div>
                <div class="space-y-1 text-[#A1A1AA]">
                  <div class="flex justify-between">
                    <span>Deviasi Rata-rata</span>
                    <span class="text-white font-medium">{{ avgPitchCents.toFixed(1) }} sen</span>
                  </div>
                  <div class="flex justify-between">
                    <span>Toleransi Konservatori</span>
                    <span class="text-white font-medium">±20 sen</span>
                  </div>
                  <div class="flex justify-between">
                    <span>Konsistensi Intonasi</span>
                    <span class="text-white font-medium">{{ pitchAccuracy }}% Stabil</span>
                  </div>
                  <div class="flex justify-between">
                    <span>Rekomendasi Latihan</span>
                    <span class="text-[#D4FF40] font-semibold">Interval {{ tessituraRangeLabel.split(' ')[0] || 'C4' }}</span>
                  </div>
                </div>
              </div>
            </transition>
          </div>
        </div>

        <!-- div_2: 460x1 Divider -->
        <div class="h-px bg-[#282824] w-full shrink-0"></div>

        <!-- 3. Pillars_List (CARDLESS: 5 Sleek 21px Rows) -->
        <div class="flex flex-col gap-2 shrink-0">
          <!-- P_1: Akurasi Nada -->
          <div class="flex flex-col gap-1">
            <div class="flex items-center justify-between text-xs">
              <div class="flex items-center gap-1.5">
                <span class="font-medium text-white">Akurasi Nada</span>
                <span class="text-[#A1A1AA] text-[11px]">(Deviasi ±{{ avgPitchCents.toFixed(1) }} sen)</span>
              </div>
              <span class="font-bold font-mono tabular-nums text-xs" :class="pitchAccuracy >= 80 ? 'text-[#D4FF40]' : 'text-[#F49E0B]'">{{ pitchAccuracy }}%</span>
            </div>
            <div class="h-[3px] bg-[#191917] rounded-full overflow-hidden">
              <div class="h-full rounded-full" :class="pitchAccuracy >= 80 ? 'bg-[#D4FF40]' : 'bg-[#F49E0B]'" :style="{ width: `${pitchAccuracy}%` }"></div>
            </div>
          </div>

          <!-- P_2: Stabilitas Pitch -->
          <div class="flex flex-col gap-1">
            <div class="flex items-center justify-between text-xs">
              <div class="flex items-center gap-1.5">
                <span class="font-medium text-white">Stabilitas Pitch</span>
                <span class="text-[#A1A1AA] text-[11px]">(Bebas Micro-Jitter)</span>
              </div>
              <span class="font-bold font-mono tabular-nums text-xs" :class="pitchStability >= 80 ? 'text-[#D4FF40]' : 'text-[#F49E0B]'">{{ pitchStability }}%</span>
            </div>
            <div class="h-[3px] bg-[#191917] rounded-full overflow-hidden">
              <div class="h-full rounded-full" :class="pitchStability >= 80 ? 'bg-[#D4FF40]' : 'bg-[#F49E0B]'" :style="{ width: `${pitchStability}%` }"></div>
            </div>
          </div>

          <!-- P_3: Kualitas Vibrato -->
          <div class="flex flex-col gap-1">
            <div class="flex items-center justify-between text-xs">
              <div class="flex items-center gap-1.5">
                <span class="font-medium text-white">Kualitas Vibrato</span>
                <span class="text-[#A1A1AA] text-[11px]">({{ vibratoRateHz > 0 ? `Modulasi ${vibratoRateHz.toFixed(1)} Hz` : 'Nada Lurus' }})</span>
              </div>
              <span class="font-bold font-mono tabular-nums text-xs" :class="vibratoQuality >= 80 ? 'text-[#D4FF40]' : 'text-[#F49E0B]'">{{ vibratoQuality }}%</span>
            </div>
            <div class="h-[3px] bg-[#191917] rounded-full overflow-hidden">
              <div class="h-full rounded-full" :class="vibratoQuality >= 80 ? 'bg-[#D4FF40]' : 'bg-[#F49E0B]'" :style="{ width: `${vibratoQuality}%` }"></div>
            </div>
          </div>

          <!-- P_4: Kontrol Napas -->
          <div class="flex flex-col gap-1">
            <div class="flex items-center justify-between text-xs">
              <div class="flex items-center gap-1.5">
                <span class="font-medium text-white">Kontrol Napas</span>
                <span class="text-[#A1A1AA] text-[11px]">(Support Diafragma)</span>
              </div>
              <span class="font-bold font-mono tabular-nums text-xs" :class="breathSupport >= 80 ? 'text-[#D4FF40]' : 'text-[#F49E0B]'">{{ breathSupport }}%</span>
            </div>
            <div class="h-[3px] bg-[#191917] rounded-full overflow-hidden">
              <div class="h-full rounded-full" :class="breathSupport >= 80 ? 'bg-[#D4FF40]' : 'bg-[#F49E0B]'" :style="{ width: `${breathSupport}%` }"></div>
            </div>
          </div>

          <!-- P_5: Resonansi -->
          <div class="flex flex-col gap-1">
            <div class="flex items-center justify-between text-xs">
              <div class="flex items-center gap-1.5">
                <span class="font-medium text-white">Resonansi</span>
                <span class="text-[#A1A1AA] text-[11px]">(Seimbang F1-F2)</span>
              </div>
              <span class="font-bold font-mono tabular-nums text-xs" :class="resonance >= 80 ? 'text-[#D4FF40]' : 'text-[#F49E0B]'">{{ resonance }}%</span>
            </div>
            <div class="h-[3px] bg-[#191917] rounded-full overflow-hidden">
              <div class="h-full rounded-full" :class="resonance >= 80 ? 'bg-[#D4FF40]' : 'bg-[#F49E0B]'" :style="{ width: `${resonance}%` }"></div>
            </div>
          </div>
        </div>

        <!-- div_stats: 460x1 Divider -->
        <div class="h-px bg-[#282824] w-full shrink-0"></div>

        <!-- 4. Voice_Acoustic_Stats_In_Col (Functional Cardlet Tiles) -->
        <div class="flex flex-col gap-2 shrink-0">
          <div class="flex items-center justify-between text-xs">
            <span class="font-semibold text-white">Parameter Akustik dan Karakter Suara:</span>
            <span class="text-[10px] text-[#A1A1AA]">Standar DSP v2.4</span>
          </div>

          <!-- 2x2 Grid Tiles -->
          <div class="grid grid-cols-2 gap-2">
            <!-- Tile_Rent -->
            <div class="min-h-[58px] p-2 rounded-[4px] bg-[#141413] border border-[#282824] flex flex-col justify-between" :title="`Rentang Tessitura: ${tessituraRangeLabel}`">
              <span class="text-[10px] text-[#A1A1AA]">Rentang dan Wilayah Nada</span>
              <span class="text-xs font-bold text-[#D4FF40] leading-tight my-0.5 truncate">{{ tessituraRangeLabel }}</span>
              <span class="text-[10px] text-[#A1A1AA]">Tessitura Optimal</span>
            </div>
            <!-- Tile_Pres -->
            <div class="min-h-[58px] p-2 rounded-[4px] bg-[#141413] border border-[#282824] flex flex-col justify-between">
              <span class="text-[10px] text-[#A1A1AA]">Presisi Intonasi</span>
              <span class="text-xs font-bold text-[#D4FF40] leading-tight my-0.5">{{ pitchAccuracy }}% In-Tune</span>
              <span class="text-[10px] text-[#A1A1AA]">Deviasi F0 ±{{ avgPitchCents.toFixed(1) }} sen</span>
            </div>
            <!-- Tile_Stab -->
            <div class="min-h-[58px] p-2 rounded-[4px] bg-[#141413] border border-[#282824] flex flex-col justify-between">
              <span class="text-[10px] text-[#A1A1AA]">Stabilitas Laring</span>
              <span class="text-xs font-bold text-[#D4FF40] leading-tight my-0.5"><span class="font-mono tabular-nums">{{ jitterPct.toFixed(2) }}%</span> Jitter, <span class="font-mono tabular-nums">{{ shimmerPct.toFixed(2) }}%</span> Shimmer</span>
              <span class="text-[10px] text-[#A1A1AA]">{{ medianF0Hz > 0 ? `Median F0: ${medianF0Hz.toFixed(1)} Hz` : 'Belum ada sinyal F0' }}</span>
            </div>
            <!-- Tile_Vibr -->
            <div class="min-h-[58px] p-2 rounded-[4px] bg-[#141413] border border-[#282824] flex flex-col justify-between">
              <span class="text-[10px] text-[#A1A1AA]">Vibrato dan Fonasi</span>
              <span class="text-xs font-bold text-[#D4FF40] leading-tight my-0.5">
                {{ vibratoRateHz > 0 ? `${vibratoRateHz.toFixed(1)} Hz (±${Math.round(vibratoExtentCents)} sen)` : 'Nada Lurus (0 Hz)' }}
              </span>
              <span class="text-[10px] text-[#A1A1AA]">Voiced Time: {{ voicedSecondsDisplay }}s</span>
            </div>
          </div>

          <!-- Reg_Box -->
          <div class="p-2 rounded-[4px] bg-[#141413] border border-[#282824] flex flex-col gap-1.5">
            <div class="flex items-center justify-between text-[11px]">
              <span class="text-[#D4D4D8] font-medium">Distribusi Register Suara:</span>
              <div class="flex items-center gap-2 font-semibold">
                <span class="text-[#D4FF40]">Chest {{ registerDistribution.chest }}%</span>
                <span class="text-[#F49E0B]">Mixed {{ registerDistribution.mixed }}%</span>
                <span class="text-[#37BDF7]">Head {{ registerDistribution.head }}%</span>
              </div>
            </div>
            <div class="h-[3.5px] bg-[#191917] rounded-full overflow-hidden flex">
              <div class="h-full bg-[#D4FF40]" :style="{ width: `${registerDistribution.chest}%` }"></div>
              <div class="h-full bg-[#F49E0B]" :style="{ width: `${registerDistribution.mixed}%` }"></div>
              <div class="h-full bg-[#37BDF7]" :style="{ width: `${registerDistribution.head}%` }"></div>
            </div>
          </div>
        </div>

        <!-- div_3: 460x1 Divider -->
        <div class="h-px bg-[#282824] w-full shrink-0"></div>

        <!-- 5. Tip_Box (CARDLESS: No enclosing card border, sits freely) -->
        <div class="flex items-start gap-2.5 shrink-0 py-1">
          <span class="material-symbols-rounded text-[#D4FF40] text-[16px] shrink-0 mt-0.5">tips_and_updates</span>
          <div class="flex-1 min-w-0">
            <span class="text-xs font-bold text-[#D4FF40] block">Saran Instruktur DSP:</span>
            <p class="text-[10.5px] text-[#A1A1AA] leading-relaxed mt-0.5">
              {{ pedagogicalAdviceText }}
            </p>
          </div>
        </div>
      </aside>

      <!-- ====================================================== -->
      <!-- RIGHT TIMELINE COLUMN (CARDLESS OUTER CONTAINER)       -->
      <!-- No card background or outer border wrapping the column.-->
      <!-- ====================================================== -->
      <main class="flex-1 min-w-0 flex flex-col gap-3 shrink-0 overflow-visible xl:overflow-hidden">
        
        <!-- 1. T_Hdr: Timeline Header & Player Controls -->
        <div class="min-h-[36px] flex flex-col sm:flex-row sm:items-center justify-between gap-2 shrink-0 border-b border-[#282824] pb-2.5">
          <!-- Left: Title & Sub -->
          <div class="min-w-0">
            <h2 class="text-sm font-semibold text-white leading-snug">Jalur Nada dan Sinkronisasi Audio</h2>
            <p class="text-[11px] text-[#A1A1AA] mt-0.5 leading-snug">Visualisasi nada interaktif dan pelacakan intonasi real-time</p>
          </div>

          <!-- Right: Putar Audio + T_Chip -->
          <div class="flex flex-wrap items-center gap-2 shrink-0">
            <span v-if="audioPlaybackNotice" class="text-[10px] text-[#F49E0B] font-medium hidden sm:inline">{{ audioPlaybackNotice }}</span>
            <button
              type="button"
              :disabled="!hasPlayableAudio"
              class="h-[28px] px-3 rounded-[4px] bg-[#191917] border border-[#282824] text-xs font-medium flex items-center gap-1.5 whitespace-nowrap shrink-0 transition-colors"
              :class="hasPlayableAudio ? 'hover:border-[#3E520A] text-white cursor-pointer' : 'text-[#52525B] opacity-50 cursor-not-allowed'"
              @click="toggleAudioPlayback"
            >
              <span v-if="!isPlayingAudio" class="material-symbols-rounded text-[14px]">play_arrow</span>
              <span v-else class="material-symbols-rounded text-[14px]">pause</span>
              <span>{{ isPlayingAudio ? 'Jeda Audio' : 'Putar Audio' }}</span>
            </button>

            <!-- T_Chip: Real Current Time / Real Total Duration -->
            <div class="h-[28px] px-2.5 rounded-[4px] bg-[#141413] border border-[#282824] text-xs font-mono font-medium flex items-center gap-1 whitespace-nowrap shrink-0">
              <span class="text-[#D4FF40] font-bold">{{ formatTimePrecise(playbackCurrentTime) }}</span>
              <span class="text-[#52525B]">/</span>
              <span class="text-[#A1A1AA]">{{ formatTimePrecise(totalDuration) }}</span>
            </div>
          </div>
        </div>

        <!-- 2. Piano_Roll_Card: 50% Top Half Workspace (Keyboard + Canvas + Wave Lane) -->
        <div class="flex-1 min-h-0 w-full bg-[#141413] border border-[#282824] rounded-[8px] flex flex-col overflow-hidden shadow-inner">
          
          <!-- Roll_Body: Adaptive KB + Master Runway Canvas (Explicit height on mobile/tablet so absolute blocks never collapse to 0px) -->
          <div class="h-[260px] sm:h-[300px] xl:h-auto xl:flex-1 xl:min-h-0 w-full flex items-stretch overflow-hidden">
            
            <!-- Dynamic Adaptive Keyboard (64px width, 16 chromatic keys centered on sung notes) -->
            <div class="w-16 h-full border-r border-[#282824] flex flex-col shrink-0 bg-[#141413] select-none">
              <div
                v-for="k in activeKeys16"
                :key="k.name"
                class="flex-1 flex items-center justify-between px-2 text-[10px] border-b border-[#1E1E1B] transition-colors"
                :class="k.isBlack ? 'bg-[#181816]' : 'bg-[#10100D]'"
              >
                <span
                  class="font-bold"
                  :class="k.tag ? 'text-[#D4FF40]' : (k.isBlack ? 'text-[#A1A1AA]' : 'text-[#A1A1AA]')"
                >
                  {{ k.name }}
                </span>
                <span
                  v-if="k.tag"
                  class="text-[8px] font-bold tracking-tight text-[#D4FF40]"
                >
                  {{ k.tag }}
                </span>
              </div>
            </div>

            <!-- G_Canvas: Master Grid & Dynamic Note Blocks -->
            <div
              ref="gridContainerRef"
              class="flex-1 h-full bg-[#0F0F0F] relative overflow-hidden cursor-pointer"
              @click="handleCanvasSeek"
            >
              <!-- Dynamic Horizontal Lane Lines -->
              <div
                v-for="(k, idx) in activeKeys16"
                :key="'lane-' + idx"
                class="absolute left-0 right-0 border-b border-[#1E1E1B]"
                :class="k.isBlack ? 'bg-[#141412]/60' : 'bg-[#0F0F0D]'"
                :style="{ top: `${idx * laneHeightPct}%`, height: `${laneHeightPct}%` }"
              ></div>

              <!-- Vertical Measure Grid Lines -->
              <div class="absolute inset-0 flex justify-between pointer-events-none">
                <div
                  v-for="b in 14"
                  :key="'v-grid-' + b"
                  class="h-full border-r border-[#191917]"
                  :style="{ left: `${(b / 14) * 100}%` }"
                ></div>
              </div>

              <!-- Real Dynamic Note Blobs from Session (Proportional Duration, Non-Overlapping) -->
              <div
                v-for="blob in dynamicNoteBlobs"
                :key="blob.id"
                class="absolute rounded-[3px] flex items-center justify-between px-1.5 text-[9.5px] font-bold shadow-sm transition-[width,left,transform,background-color,border-color] duration-150 select-none cursor-pointer overflow-hidden"
                :class="[
                  blob.cents < -15 ? 'bg-[#F49E0B] text-[#0F0F0F] ring-1 ring-white/80' : (blob.cents > 15 ? 'bg-[#EE4444] text-[#0F0F0F]' : 'bg-[#D4FF40] text-[#0F0F0F]'),
                  isBlobActive(blob) ? 'ring-2 ring-white scale-[1.02] z-20' : 'z-10'
                ]"
                :style="{
                  left: `${blob.leftPct}%`,
                  top: `calc(${getBlobRow(blob) * laneHeightPct}% + 2px)`,
                  width: `${blob.widthPct}%`,
                  minWidth: '8px',
                  height: `calc(${laneHeightPct}% - 4px)`
                }"
                :title="`${blob.note} (${blob.register}) • ${blob.cents >= 0 ? '+' : ''}${blob.cents.toFixed(1)}c • ${blob.start.toFixed(2)}s (${blob.dur.toFixed(2)}s)`"
                @click.stop="seekToTime(blob.start)"
              >
                <span v-if="blob.widthPct >= 5" class="truncate leading-none">
                  {{ blob.widthPct >= 15 ? `${blob.note} (${blob.register})` : blob.note }}
                </span>
                <span v-if="blob.widthPct >= 12" class="text-[8.5px] opacity-90 ml-1 shrink-0 leading-none">
                  {{ blob.cents >= 0 ? '+' : '' }}{{ blob.cents.toFixed(1) }}c
                </span>
              </div>

              <!-- Laser Scrubber Playhead -->
              <div
                class="absolute top-0 bottom-0 w-[2px] bg-[#EE4444] z-30 pointer-events-none transition-[width,left,transform,background-color,border-color] duration-75"
                :style="{ left: `${playheadPercent}%` }"
              >
                <div class="w-2.5 h-2.5 rounded-full bg-[#EE4444] -translate-x-[4px] -translate-y-1 shadow-sm"></div>
              </div>
            </div>
          </div>

          <!-- Wave_Lane (FigCraft Exact 1:1, 910x34px) -->
          <div class="h-[34px] bg-[#141413] border-t border-[#282824] px-3.5 flex items-center justify-start gap-3 text-xs text-[#A1A1AA] shrink-0">
            <span class="w-[54px] shrink-0 text-[9px] font-semibold text-[#A1A1AA]">Audio PCM</span>
            <div class="flex-1 h-full flex items-center justify-between gap-[3px] py-1 px-1 overflow-hidden">
              <span
                v-for="(h, i) in dynamicPcmBars"
                :key="'pcm-' + i"
                class="w-[3px] rounded-full transition-[width,left,transform,background-color,border-color] duration-75"
                :class="i / dynamicPcmBars.length <= playheadPercent / 100 ? 'bg-[#D4FF40]' : 'bg-[#282824]'"
                :style="{ height: `${Math.max(4, h)}px` }"
              ></span>
            </div>
          </div>
        </div>

        <!-- 3. Anomaly_Section: 50% Bottom Half (Card Container matching Piano Roll) -->
        <div class="flex-1 min-h-0 w-full bg-[#141413] border border-[#282824] rounded-[8px] p-3 flex flex-col gap-2.5 overflow-visible xl:overflow-hidden shadow-sm">
          
          <!-- Header: Title + Dynamic Filter Tabs -->
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs shrink-0">
            <h3 class="font-bold text-white text-xs">Titik Anomali Intonasi Nada Terdeteksi</h3>
            
            <div class="flex flex-wrap items-center gap-1.5 text-[11px] sm:text-xs font-semibold">
              <button
                type="button"
                class="min-h-[28px] px-2.5 sm:px-3 py-1 rounded-[4px] whitespace-nowrap shrink-0 transition-colors cursor-pointer"
                :class="activeFilter === 'all' ? 'bg-[#D4FF40] text-[#0F0F0F] font-bold' : 'bg-[#191917] border border-[#282824] text-[#A1A1AA] hover:text-white'"
                @click="activeFilter = 'all'"
              >
                Semua ({{ allCount }})
              </button>
              <button
                type="button"
                class="min-h-[28px] px-2.5 sm:px-3 py-1 rounded-[4px] whitespace-nowrap shrink-0 transition-colors cursor-pointer"
                :class="activeFilter === 'flat' ? 'bg-[#D4FF40] text-[#0F0F0F] font-bold' : 'bg-[#191917] border border-[#282824] text-[#A1A1AA] hover:text-[#F49E0B]'"
                @click="activeFilter = 'flat'"
              >
                Hanya Flat ({{ flatCount }})
              </button>
              <button
                type="button"
                class="min-h-[28px] px-2.5 sm:px-3 py-1 rounded-[4px] whitespace-nowrap shrink-0 transition-colors cursor-pointer"
                :class="activeFilter === 'sharp' ? 'bg-[#D4FF40] text-[#0F0F0F] font-bold' : 'bg-[#191917] border border-[#282824] text-[#A1A1AA] hover:text-[#EE4444]'"
                @click="activeFilter = 'sharp'"
              >
                Hanya Sharp ({{ sharpCount }})
              </button>
            </div>
          </div>

          <!-- Dynamic Anomaly Cue Rows -->
          <div class="space-y-2 xl:overflow-y-auto xl:pr-0.5 flex-1 min-h-0">
            <div v-if="filteredAnomalies.length === 0" class="p-4 text-center text-xs text-[#A1A1AA] bg-[#141413] rounded-[6px] border border-[#282824]">
              Tidak terdeteksi deviasi anomali intonasi pada kategori ini (semua nada dalam toleransi presisi).
            </div>

            <div
              v-for="item in filteredAnomalies"
              :key="item.id"
              class="min-h-[52px] rounded-[6px] p-2.5 sm:px-3 flex flex-wrap md:flex-nowrap items-center justify-between gap-x-3 gap-y-2 transition-colors cursor-pointer shrink-0"
              :class="isCueActive(item) ?'bg-[#191917] border border-[#D4FF40]':'bg-[#141413] border border-[#282824] hover:border-[#3E520A]'"
              @click="seekToTime(item.timestamp)"
            >
              <!-- B_Jump: Timestamp Jump Button -->
              <button
                type="button"
                class="h-8 px-2.5 rounded-[4px] border text-xs font-mono font-bold flex items-center gap-1.5 whitespace-nowrap shrink-0 transition-colors"
                :class="isCueActive(item) ? 'bg-[#2B3714] border-[#D4FF40] text-[#D4FF40]' : 'bg-[#282824] border-[#3E3E3E] text-white'"
              >
                <span class="material-symbols-rounded text-[14px]">play_arrow</span>
                <span>{{ item.timeDisplay }}</span>
              </button>

              <!-- N_Blk: Note & Cents -->
              <div class="min-w-[100px] md:w-[116px] shrink-0 flex flex-col justify-center">
                <span class="font-bold text-xs text-white">Nada {{ item.note }}</span>
                <span class="text-[11px] sm:text-xs font-semibold whitespace-nowrap" :class="item.cents < 0 ? 'text-[#F49E0B]' : 'text-[#EE4444]'">
                  <span class="font-mono tabular-nums">{{ item.cents > 0 ? `+${item.cents}` : item.cents }}</span> sen ({{ item.cents < 0 ? 'Flat' : 'Sharp' }})
                </span>
              </div>

              <!-- T_Box: Description & Active Status (Full width line 2 on mobile, middle flex-1 on desktop) -->
              <div class="order-last w-full md:order-none md:w-auto md:flex-1 min-w-0 flex flex-col justify-center pt-1.5 md:pt-0 border-t border-white/[0.06] md:border-t-0">
                <p class="text-[11.5px] sm:text-xs text-[#A1A1AA] leading-relaxed md:truncate">
                  {{ item.desc }}
                </p>
                <span v-if="isCueActive(item)" class="text-[11px] font-semibold text-[#D4FF40]">
                  Sedang Diputar (Live Playback Sync)
                </span>
              </div>

              <!-- Action: Trigger Targeted Drill Modal -->
              <button
                type="button"
                class="h-7 px-2.5 rounded-[4px] bg-[#191917] hover:bg-[#1A2204] border border-[#282824] hover:border-[#D4FF40] text-[11px] sm:text-xs font-semibold text-[#D4FF40] whitespace-nowrap shrink-0 cursor-pointer transition-colors ml-auto md:ml-0"
                @click.stop="openTargetedDrill(item)"
                title="Buka Latihan Terarah"
              >
                Latih Terarah
              </button>
            </div>
          </div>
        </div>
      </main>
    </div>

    <!-- ======================================================== -->
    <!-- 3. BOTTOM STATUS BAR (1392x26px, FigCraft Exact 1:1)     -->
    <!-- ======================================================== -->
    <footer class="print:hidden min-h-[26px] flex flex-wrap lg:flex-nowrap items-center justify-between gap-x-4 gap-y-1 px-2 text-xs text-[#A1A1AA] shrink-0 mt-1">
      <div class="flex flex-wrap items-center gap-x-2 gap-y-0.5 min-w-0">
        <span
          class="w-1.5 h-1.5 rounded-full shrink-0"
          :class="!hasSessionData && !isErrorState ? 'bg-[#F59E0B]' : (isErrorState ? 'bg-[#EE4444]' : 'bg-[#10B981]')"
        ></span>
        <span>{{ isCloudVerified ? 'Rapor Terverifikasi dan Tersimpan di Database' : 'Pratinjau Rapor Sesi Lokal' }}</span>
        <span v-if="hasSessionData" class="text-[#52525B] hidden sm:inline">/ ID #{{ sessionId }}</span>
        <span v-else class="text-[#52525B] hidden sm:inline">/ Status: {{ isErrorState ? 'Evaluasi Gagal (< 5.0s)' : 'Belum Ada Data Rekaman' }}</span>
        <span class="text-[#52525B] hidden sm:inline">/ DSP McLeod YIN v2.4</span>
      </div>
      <div class="hidden lg:block text-[10px] text-[#52525B] whitespace-nowrap shrink-0">
        Mesin Analisis: DSP YIN v2.4, WebAudio FFT 60 FPS, Standar Konservatori Musik
      </div>
    </footer>

    <!-- ======================================================== -->
    <!-- 4. MODALS (Screen 07, Screen 08, Screen 09 FigCraft)     -->
    <!-- ======================================================== -->

    <!-- A. Targeted_Drill_Modal (Screen_Report_07: 640x357px) -->
    <div
      v-if="showTargetedDrillModal"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm"
      @click.self="showTargetedDrillModal = false"
    >
      <div class="w-[640px] max-w-[calc(100vw-32px)] bg-[#141413] border border-[#282824] rounded-[8px] p-6 shadow-2xl flex flex-col justify-between gap-4 font-sans text-xs">
        <div class="flex items-start justify-between pb-3 border-b border-[#282824]">
          <div>
            <h2 class="text-base font-semibold text-white tracking-tight">
              Latihan Vokal Terarah Berdasarkan Evaluasi
            </h2>
            <p class="text-xs text-[#A1A1AA] mt-0.5">
              Kurikulum otomatis dirancang untuk memperbaiki anomali nada terdeteksi.
            </p>
          </div>
          <button
            type="button"
            class="w-7 h-7 rounded-[4px] bg-[#191917] border border-[#282824] hover:text-white text-[#A1A1AA] flex items-center justify-center cursor-pointer transition-colors"
            @click="showTargetedDrillModal = false"
          >
            <span class="material-symbols-rounded text-[16px]">close</span>
          </button>
        </div>

        <div class="space-y-3">
          <div
            v-for="(drill, idx) in targetedDrills"
            :key="drill.id"
            class="p-3.5 rounded-[6px] bg-[#191917] border border-[#282824] space-y-1"
          >
            <div class="flex items-center justify-between gap-2 text-xs">
              <span class="font-bold text-[#D4FF40]">Latihan {{ idx + 1 }}: {{ drill.heading }}</span>
              <span class="text-[#A1A1AA] shrink-0">{{ drill.meta }}</span>
            </div>
            <div class="text-xs font-semibold text-white">{{ drill.moduleTitle }}</div>
            <p class="text-[11px] text-[#A1A1AA]">
              {{ drill.description }}
            </p>
          </div>
        </div>

        <div class="flex items-center justify-between pt-3 border-t border-[#282824]">
          <span class="text-[10.5px] text-[#A1A1AA]">
            Data hasil latihan akan otomatis terhubung ke rapor berikutnya
          </span>
          <button
            type="button"
            class="h-9 px-4 rounded-[6px] bg-[#D4FF40] text-[#0F0F0F] text-xs font-bold flex items-center gap-2 hover:bg-[#c6f030] transition-colors cursor-pointer"
            @click="$router.push(targetedDrills[0]?.studioRoute || '/studio?catalog=1')"
          >
            <span>Mulai Modul Latihan Sekarang</span>
            <span class="material-symbols-rounded text-[16px]">arrow_forward</span>
          </button>
        </div>
      </div>
    </div>

    <!-- B. A4_Cert_Modal (Screen_Report_08: 780x596px) -->
    <div
      v-if="showA4CertModal"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/85 backdrop-blur-sm"
      @click.self="showA4CertModal = false"
    >
      <div class="w-[780px] max-w-[calc(100vw-32px)] bg-[#141413] border border-[#282824] rounded-[8px] p-6 shadow-2xl flex flex-col gap-4 font-sans text-xs">
        <div class="flex items-start justify-between pb-3 border-b border-[#282824]">
          <div>
            <h2 class="text-base font-semibold text-white tracking-tight">
              Pratinjau Sertifikat Resmi Konservatori A4
            </h2>
            <p class="text-xs text-[#A1A1AA] mt-0.5">
              Dokumen standar ISO 216 siap dicetak atau diunduh dalam format vektor PDF.
            </p>
          </div>
          <button
            type="button"
            class="w-7 h-7 rounded-[4px] bg-[#191917] border border-[#282824] hover:text-white text-[#A1A1AA] flex items-center justify-center cursor-pointer transition-colors"
            @click="showA4CertModal = false"
          >
            <span class="material-symbols-rounded text-[16px]">close</span>
          </button>
        </div>

        <div class="bg-white text-zinc-900 rounded-[6px] p-6 border-2 border-zinc-800 shadow-lg space-y-4">
          <div class="flex items-center justify-between border-b-2 border-zinc-900 pb-2.5">
            <div>
              <div class="text-[10px] font-bold text-zinc-500">
                Institut Musik Bio-Akustik VocalSense
              </div>
              <div class="text-lg font-bold tracking-tight text-zinc-900">
                Sertifikat Kelayakan Vokal
              </div>
            </div>
            <div class="text-right text-[10px] font-semibold text-zinc-600 tabular-nums">
              No. Reg: VS-REC-{{ sessionId }}
            </div>
          </div>

          <div class="text-xs space-y-1">
            <span class="text-zinc-500 text-[10px] block">Diberikan kepada penyanyi vokal:</span>
            <div class="text-xl font-black text-zinc-900 tracking-tight">
              {{ user ? user.name : 'Vokalis VocalSense' }}
            </div>
            <div class="text-[11px] font-semibold text-zinc-700">
              Klasifikasi Vokal: {{ vocalFachDisplay }}, Rentang Nada: {{ tessituraRangeLabel }}
            </div>
            <p class="text-[11px] text-zinc-600 leading-relaxed pt-1">
              Telah menyelesaikan sesi evaluasi vokal komprehensif bio-akustik DSP YIN v2.4 dan meraih Skor Agregat <strong>{{ displayedScore }}</strong> dari 100 dengan predikat <strong>{{ calmPredicateText }}</strong>.
            </p>
          </div>

          <div class="grid grid-cols-5 gap-2 text-center pt-1 border-t border-zinc-200">
            <div class="p-1.5 bg-zinc-100 rounded border border-zinc-300">
              <span class="text-[9px] text-zinc-600 block">Akurasi Nada</span>
              <span class="text-sm font-bold text-zinc-900">{{ pitchAccuracy }}%</span>
            </div>
            <div class="p-1.5 bg-zinc-100 rounded border border-zinc-300">
              <span class="text-[9px] text-zinc-600 block">Stabilitas Pitch</span>
              <span class="text-sm font-bold text-zinc-900">{{ pitchStability }}%</span>
            </div>
            <div class="p-1.5 bg-zinc-100 rounded border border-zinc-300">
              <span class="text-[9px] text-zinc-600 block">Kualitas Vibrato</span>
              <span class="text-sm font-bold text-zinc-900">{{ vibratoQuality }}%</span>
            </div>
            <div class="p-1.5 bg-zinc-100 rounded border border-zinc-300">
              <span class="text-[9px] text-zinc-600 block">Kontrol Napas</span>
              <span class="text-sm font-bold text-zinc-900">{{ breathSupport }}%</span>
            </div>
            <div class="p-1.5 bg-zinc-100 rounded border border-zinc-300">
              <span class="text-[9px] text-zinc-600 block">Resonansi</span>
              <span class="text-sm font-bold text-zinc-900">{{ resonance }}%</span>
            </div>
          </div>

          <div class="flex items-center justify-between pt-2 border-t border-zinc-300 text-[10px] text-zinc-500">
            <div>
              <span class="font-bold text-zinc-700 block">Sistem Evaluasi Akustik Otomatis VocalSense AI</span>
              <span>ID Sesi #{{ sessionId }}, {{ sessionDateFormatted }}</span>
            </div>
            <div class="text-right">
              <span class="font-bold text-zinc-800 block">DSP YIN CMNDF + 3-Band FFT</span>
              <span>{{ isCloudVerified ? 'Tersimpan di Database Akun' : 'Pratinjau Lokal' }}</span>
            </div>
          </div>
        </div>

        <div class="flex items-center justify-between pt-2">
          <span class="text-[11px] text-[#A1A1AA]">
            Ukuran cetak 210 x 297 mm, resolusi 300 DPI siap cetak
          </span>
          <div class="flex items-center gap-2">
            <button
              type="button"
              class="h-8 px-3 rounded-[4px] bg-[#191917] border border-[#282824] hover:border-[#D4FF40] text-white text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
              @click="triggerPrint"
            >
              <span class="material-symbols-rounded text-[14px]">print</span>
              <span>Cetak Sertifikat</span>
            </button>
            <button
              type="button"
              class="h-8 px-4 rounded-[4px] bg-[#D4FF40] text-[#0F0F0F] text-xs font-bold flex items-center gap-1.5 hover:bg-[#c6f030] cursor-pointer"
              @click="triggerPrint"
            >
              <span>Unduh PDF Vektor</span>
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- C. Export_Data_Modal (Screen_Report_09: 580x442px) -->
    <div
      v-if="showExportModal"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm"
      @click.self="showExportModal = false"
    >
      <div class="w-[580px] max-w-[calc(100vw-32px)] bg-[#141413] border border-[#282824] rounded-[8px] p-6 shadow-2xl flex flex-col gap-4 font-sans text-xs">
        <div class="flex items-start justify-between pb-3 border-b border-[#282824]">
          <div>
            <h2 class="text-base font-semibold text-white tracking-tight">
              Ekspor Data Analisis Bio-Akustik
            </h2>
            <p class="text-xs text-[#A1A1AA] mt-0.5">
              Pilih format berkas untuk integrasi DAW atau arsip data vokal.
            </p>
          </div>
          <button
            type="button"
            class="w-7 h-7 rounded-[4px] bg-[#191917] border border-[#282824] hover:text-white text-[#A1A1AA] flex items-center justify-center cursor-pointer transition-colors"
            @click="showExportModal = false"
          >
            <span class="material-symbols-rounded text-[16px]">close</span>
          </button>
        </div>

        <div class="space-y-2">
          <div class="p-3 rounded-[6px] bg-[#191917] border border-[#282824] flex items-center justify-between">
            <div>
              <div class="font-bold text-white text-xs">Laporan Konservatori Resmi (PDF)</div>
              <div class="text-[10px] text-[#A1A1AA]">Dokumen sertifikat evaluasi standar A4 300 DPI</div>
            </div>
            <button type="button" @click="triggerPrint" class="h-7 px-3 rounded-[4px] bg-[#141413] border border-[#282824] hover:border-[#D4FF40] text-xs font-semibold text-[#D4FF40] cursor-pointer">
              Unduh PDF
            </button>
          </div>

          <div class="p-3 rounded-[6px] bg-[#191917] border border-[#282824] flex items-center justify-between">
            <div>
              <div class="font-bold text-white text-xs">Rekaman Audio Master (WAV)</div>
              <div class="text-[10px] text-[#A1A1AA]">16-bit PCM WAV Uncompressed dari rekaman sesi ini</div>
            </div>
            <button type="button" @click="exportAudioWav" class="h-7 px-3 rounded-[4px] bg-[#141413] border border-[#282824] hover:border-[#D4FF40] text-xs font-semibold text-[#D4FF40] cursor-pointer">
              Unduh WAV
            </button>
          </div>

          <div class="p-3 rounded-[6px] bg-[#191917] border border-[#282824] flex items-center justify-between">
            <div>
              <div class="font-bold text-white text-xs">Jalur Melodi Pitch Track (MIDI)</div>
              <div class="text-[10px] text-[#A1A1AA]">Format Standard MIDI File Type 0 dari server</div>
            </div>
            <button type="button" @click="exportMidi" class="h-7 px-3 rounded-[4px] bg-[#141413] border border-[#282824] hover:border-[#D4FF40] text-xs font-semibold text-[#D4FF40] cursor-pointer">
              Unduh MIDI
            </button>
          </div>

          <p v-if="exportStatusMsg" class="text-[11px] text-[#F49E0B] font-medium pt-1">
            {{ exportStatusMsg }}
          </p>

          <div class="p-3 rounded-[6px] bg-[#191917] border border-[#282824] flex items-center justify-between">
            <div>
              <div class="font-bold text-white text-xs">Telemetri Bio-Akustik Mentah (JSON)</div>
              <div class="text-[10px] text-[#A1A1AA]">Kurva intonasi, formant, dan kestabilan vokal</div>
            </div>
            <button type="button" @click="exportJson" class="h-7 px-3 rounded-[4px] bg-[#141413] border border-[#282824] hover:border-[#D4FF40] text-xs font-semibold text-[#D4FF40] cursor-pointer">
              Unduh JSON
            </button>
          </div>
        </div>
      </div>
    </div>

    <StudioBurgerDrawer
      :open="isNavOpen"
      page-title="Rapor Diagnostik Vokal"
      page-subtitle="Evaluasi 5 Pilar Akustik Vokal"
      status-badge="Tersinkronisasi"
      @close="isNavOpen = false"
    />

  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue';
import StudioBurgerDrawer from '../components/StudioBurgerDrawer.vue';
import { useRouter, useRoute } from 'vue-router';
import { api, clearAuth, isAdminUser, getAuthenticatedAudioUrl } from '@/api/client';
import { getAudioTake } from '@/lib/audioStorage';
import { decodeBlobToAudioBuffer, extractWaveformPeaks, sliceAudioBufferToWavBlob } from '../utils/audioWav';

const router = useRouter();
const route = useRoute();

const isNavOpen = ref(false);
const showRadarHUD = ref(false);
const showA4CertModal = ref(false);
const showExportModal = ref(false);
const showTargetedDrillModal = ref(false);
const selectedDrillNote = ref('');
const selectedDrillAnomaly = ref(null);

const activeFilter = ref('all'); // 'all' | 'flat' | 'sharp'

// Real Report State
const hasSessionData = ref(false);
const isErrorState = ref(false);
const isCloudVerified = ref(false);
const hasPlayableAudio = ref(false);
const audioPlaybackNotice = ref('');
const exportStatusMsg = ref('');
const decodedWaveformBars = ref([]);
const reportData = ref({});
const sessionId = ref(null);
const token = ref(localStorage.getItem('vs_token'));
const user = ref(JSON.parse(localStorage.getItem('vs_user') || 'null'));
const isLoggedIn = computed(() => !!token.value && !!user.value);

const currentUserInitials = computed(() => {
  if (user.value && user.value.name) {
    const parts = user.value.name.trim().split(/\s+/);
    if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
    return parts[0].slice(0, 2).toUpperCase();
  }
  return 'VS';
});
const currentUserAvatar = computed(() => user.value?.avatar_url || null);

function syncAuth() {
  token.value = localStorage.getItem('vs_token');
  user.value = JSON.parse(localStorage.getItem('vs_user') || 'null');
}

const currentUserName = computed(() => (user.value && user.value.name ? user.value.name : 'Vokalis VocalSense'));
const currentUserTier = computed(() => (user.value && user.value.tier ? user.value.tier : 'Free Tier'));
const isAdmin = computed(() => isAdminUser(user.value));

async function handleLogout() {
  try {
    await api.logout();
  } catch {}
  clearAuth();
  user.value = null;
  token.value = null;
  isNavOpen.value = false;
  router.push('/login');
}

// Dynamic Real Metrics (0 when missing/silent, never inflated)
const acousticMeta = computed(() => {
  const raw = reportData.value.acoustic_meta;
  if (!raw) return {};
  if (typeof raw === 'object') return raw;
  try {
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
});

const displayedScore = computed(() => {
  const sc = reportData.value.overall_score ?? reportData.value.overallScore;
  return sc != null ? Math.round(Number(sc)) : 0;
});

const pitchAccuracy = computed(() => {
  const v = reportData.value.pitch_accuracy ?? reportData.value.pitchAccuracy;
  return v != null ? Math.round(Number(v)) : 0;
});

const pitchStability = computed(() => {
  const v = reportData.value.stability ?? reportData.value.pitchStability;
  return v != null ? Math.round(Number(v)) : 0;
});

const vibratoQuality = computed(() => {
  const v = reportData.value.vibrato ?? reportData.value.vibratoQuality;
  return v != null ? Math.round(Number(v)) : 0;
});

const breathSupport = computed(() => {
  const v = reportData.value.breath_support ?? reportData.value.breathSupport;
  return v != null ? Math.round(Number(v)) : 0;
});

const resonance = computed(() => {
  const v = reportData.value.resonance;
  return v != null ? Math.round(Number(v)) : 0;
});

const avgPitchCents = computed(() => {
  const v = reportData.value.avg_pitch_cents ?? acousticMeta.value?.avg_pitch_cents;
  return v != null ? Number(v) : 0;
});

const vibratoRateHz = computed(() => {
  const v = acousticMeta.value?.vibrato_rate_hz;
  return v != null ? Number(v) : 0;
});

const vibratoExtentCents = computed(() => {
  const v = acousticMeta.value?.vibrato_extent_cents;
  return v != null ? Number(v) : 0;
});

const jitterPct = computed(() => {
  const v = acousticMeta.value?.jitter_pct;
  return v != null ? Number(v) : 0;
});

const shimmerPct = computed(() => {
  const v = acousticMeta.value?.shimmer_pct;
  return v != null ? Number(v) : 0;
});

const medianF0Hz = computed(() => {
  const v = acousticMeta.value?.median_f0_hz;
  return v != null ? Number(v) : 0;
});

const totalDuration = computed(() => {
  const d = reportData.value.duration_seconds ?? reportData.value.durationSeconds;
  if (d != null && Number(d) > 0) return Number(d);
  return 0;
});

const voicedSecondsDisplay = computed(() => {
  const v = acousticMeta.value?.voiced_seconds;
  if (v != null) return Number(v).toFixed(1);
  return totalDuration.value.toFixed(1);
});

const tessituraRangeLabel = computed(() => {
  let notes = [];
  if (reportData.value.notes_detected) {
    notes = String(reportData.value.notes_detected).split(/[,•\s]+/).filter(Boolean);
  } else if (reportData.value.notesDetected) {
    notes = String(reportData.value.notesDetected).split(/[,•\s]+/).filter(Boolean);
  } else if (Array.isArray(reportData.value.notes) && reportData.value.notes.length > 0) {
    notes = reportData.value.notes.map(n => n.note).filter(Boolean);
  }

  if (notes.length > 0) {
    const midis = notes.map(n => noteNameToMidi(n)).filter(m => m > 0);
    if (midis.length > 0) {
      const minM = Math.min(...midis);
      const maxM = Math.max(...midis);
      const minNote = midiToNoteName(minM);
      const maxNote = midiToNoteName(maxM);
      const semitones = maxM - minM;
      if (minM === maxM) {
        return `${minNote} (1 Nada)`;
      }
      return `${minNote} - ${maxNote} (${semitones} Semiton)`;
    }
  }
  return 'Belum terdeteksi';
});

const vocalFachDisplay = computed(() => {
  if (reportData.value.vocal_fach) return reportData.value.vocal_fach;
  if (reportData.value.vocalFach) return reportData.value.vocalFach;
  if (user.value && user.value.voice_type) return user.value.voice_type;
  // Infer from detected range if possible
  const range = tessituraRangeLabel.value.toUpperCase();
  if (range.includes('D2') || range.includes('C2') || range.includes('E2')) return 'Bass / Bariton';
  if (range.includes('G4') || range.includes('C5')) return 'Tenor';
  if (range.includes('A5') || range.includes('C6')) return 'Sopran';
  return 'Belum terkalibrasi';
});

const calmPredicateText = computed(() => {
  const sc = displayedScore.value;
  if (sc >= 90) return 'Sangat Baik (Standar Konservatori)';
  if (sc >= 80) return 'Baik (Kriteria Konservatori Terpenuhi)';
  if (sc >= 70) return 'Cukup (Perlu Stabilisasi Nada)';
  return 'Perlu Latihan Dasar Intonasi';
});

const sessionDateFormatted = computed(() => {
  if (reportData.value.created_at) {
    try {
      const dt = new Date(reportData.value.created_at);
      if (!Number.isNaN(dt.getTime())) {
        return dt.toLocaleDateString('id-ID', { day: '2-digit', month: 'short', year: 'numeric' });
      }
    } catch {}
  }
  return '—';
});

const NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];

function noteNameToMidi(str) {
  if (!str) return 60;
  const match = String(str).trim().match(/^([A-Ga-g]#?)(-?\d+)$/);
  if (!match) return 60;
  const noteName = match[1].toUpperCase();
  const oct = parseInt(match[2], 10);
  const noteIdx = NOTE_NAMES.indexOf(noteName);
  if (noteIdx === -1) return 60;
  return (oct + 1) * 12 + noteIdx;
}

function midiToNoteName(m) {
  const noteClass = NOTE_NAMES[((m % 12) + 12) % 12];
  const octave = Math.floor(m / 12) - 1;
  return `${noteClass}${octave}`;
}

// Dynamic Pedagogical Advice with structured formatting (Never raw JSON)
const pedagogicalAdviceText = computed(() => {
  if (reportData.value.recommendations) {
    let recs = reportData.value.recommendations;
    if (typeof recs === 'string') {
      try {
        const parsed = JSON.parse(recs);
        if (Array.isArray(parsed) && parsed.length > 0) {
          recs = parsed;
        }
      } catch (e) {}
    }
    const isMockRec = Array.isArray(recs) && recs.some(r =>
      typeof r === 'object' && r.description && r.description.includes('G4 ke C5')
    );

    if (Array.isArray(recs) && recs.length > 0 && !isMockRec) {
      return recs.map(r => {
        if (typeof r === 'string') return r;
        return `${r.title ? r.title + ': ' : ''}${r.description || r.desc || ''}`;
      }).filter(Boolean).join('; ');
    } else if (typeof recs === 'string' && recs.trim().length > 0 && !recs.startsWith('[') && !recs.includes('G4 ke C5')) {
      return recs;
    }
  }
  const anomalies = dynamicAnomalies.value;
  if (anomalies.length > 0) {
    const notesStr = Array.from(new Set(anomalies.map(a => a.note))).slice(0, 3).join(', ');
    return `Terdeteksi ${anomalies.length} anomali intonasi pada nada transisi ${notesStr}. Latih kestabilan interval dengan modul Solfeggio Pentatonik untuk memperkuat kontrol register vokal.`;
  }
  return 'Stabilitas intonasi vokal dan formasi resonan optimal. Pertahankan pemanasan semi-occluded vocal tract sebelum sesi rekaman berikutnya.';
});

// Real Register Distribution Computed from acoustic_meta or actual sung notes
const registerDistribution = computed(() => {
  const m = acousticMeta.value;
  if (
    m &&
    (m.resonance_chest_pct != null || m.resonance_mask_pct != null || m.resonance_head_pct != null)
  ) {
    const chest = Math.round(Number(m.resonance_chest_pct || 0));
    const mixed = Math.round(Number(m.resonance_mask_pct || 0));
    const head = Math.round(Number(m.resonance_head_pct || 0));
    if (chest + mixed + head > 0) {
      return { chest, mixed, head };
    }
  }
  const blobs = dynamicNoteBlobs.value;
  if (!blobs || blobs.length === 0) {
    return { chest: 0, mixed: 0, head: 0 };
  }
  let chestCnt = 0;
  let mixedCnt = 0;
  let headCnt = 0;
  for (const b of blobs) {
    const reg = String(b.register || '').toLowerCase();
    if (reg.includes('head')) headCnt++;
    else if (reg.includes('mix')) mixedCnt++;
    else chestCnt++;
  }
  const tot = Math.max(1, chestCnt + mixedCnt + headCnt);
  const chest = Math.round((chestCnt / tot) * 100);
  const mixed = Math.round((mixedCnt / tot) * 100);
  const head = Math.max(0, 100 - chest - mixed);
  return { chest, mixed, head };
});

// Mathematical Calculation of 5-Pillar Radar Points (Matching Exact Concentric Regular Pentagon Rings)
const radarPolygonPoints = computed(() => {
  const cx = 230;
  const cy = 106;
  const maxR = 68;

  const r0 = (Math.max(5, Math.min(100, pitchAccuracy.value)) / 100) * maxR;
  const r1 = (Math.max(5, Math.min(100, pitchStability.value)) / 100) * maxR;
  const r2 = (Math.max(5, Math.min(100, vibratoQuality.value)) / 100) * maxR;
  const r3 = (Math.max(5, Math.min(100, breathSupport.value)) / 100) * maxR;
  const r4 = (Math.max(5, Math.min(100, resonance.value)) / 100) * maxR;

  const x0 = cx;
  const y0 = cy - r0;

  const x1 = cx + r1 * 0.9510565;
  const y1 = cy - r1 * 0.3090170;

  const x2 = cx + r2 * 0.5877853;
  const y2 = cy + r2 * 0.8090170;

  const x3 = cx - r3 * 0.5877853;
  const y3 = cy + r3 * 0.8090170;

  const x4 = cx - r4 * 0.9510565;
  const y4 = cy - r4 * 0.3090170;

  return {
    polygon: `${x0.toFixed(1)},${y0.toFixed(1)} ${x1.toFixed(1)},${y1.toFixed(1)} ${x2.toFixed(1)},${y2.toFixed(1)} ${x3.toFixed(1)},${y3.toFixed(1)} ${x4.toFixed(1)},${y4.toFixed(1)}`,
    dots: [
      { x: x0 - 3, y: y0 - 3 },
      { x: x1 - 3, y: y1 - 3 },
      { x: x2 - 3, y: y2 - 3 },
      { x: x3 - 3, y: y3 - 3 },
      { x: x4 - 3, y: y4 - 3 }
    ]
  };
});

// Adaptive Chromatic Keys dynamically sized to the actual sung vocal range (+padding)
const activeKeys16 = computed(() => {
  let rawMidis = [];
  let rawList = [];
  if (Array.isArray(reportData.value.notes) && reportData.value.notes.length > 0) {
    rawList = reportData.value.notes;
  } else if (reportData.value.piano_roll_data) {
    try {
      const parsed = JSON.parse(reportData.value.piano_roll_data);
      if (Array.isArray(parsed)) rawList = parsed;
    } catch {}
  }
  if (rawList.length > 0) {
    rawMidis = rawList
      .map(n => (n.midiNote != null ? Number(n.midiNote) : (n.midi != null ? Number(n.midi) : noteNameToMidi(n.note))))
      .filter(m => m > 0);
  }
  if (reportData.value.notes_detected) {
    const parts = String(reportData.value.notes_detected).split(/[,•\s]+/).filter(Boolean);
    parts.forEach(p => {
      const m = noteNameToMidi(p);
      if (m > 0) rawMidis.push(m);
    });
  }

  let minMidi = 53; // F3 default
  let maxMidi = 68; // G#4 default
  if (rawMidis.length > 0) {
    const minM = Math.min(...rawMidis);
    const maxM = Math.max(...rawMidis);
    minMidi = Math.max(21, minM - 2);
    maxMidi = Math.min(96, maxM + 2);
    // Keep at least 10 semitones visible for comfortable vertical proportion, capped at 26
    while (maxMidi - minMidi + 1 < 10) {
      if (maxMidi < 96) maxMidi++;
      if (maxMidi - minMidi + 1 < 10 && minMidi > 21) minMidi--;
    }
    if (maxMidi - minMidi + 1 > 26) {
      const center = Math.round((minM + maxM) / 2);
      minMidi = Math.max(21, center - 12);
      maxMidi = Math.min(96, minMidi + 25);
    }
  } else {
    const range = tessituraRangeLabel.value.toUpperCase();
    let centerMidi = 60;
    if (range.includes('2')) centerMidi = 46;
    else if (range.includes('5') || range.includes('6')) centerMidi = 74;
    maxMidi = Math.min(96, Math.max(45, centerMidi + 6));
    minMidi = maxMidi - 11;
  }

  const keys = [];
  for (let m = maxMidi; m >= minMidi; m--) {
    const noteLetter = NOTE_NAMES[((m % 12) + 12) % 12];
    const oct = Math.floor(m / 12) - 1;
    const name = `${noteLetter}${oct}`;
    const isBlack = [1, 3, 6, 8, 10].includes(((m % 12) + 12) % 12);
    let tag = null;
    if (name === 'C5' || (name === 'G3' && minMidi < 45)) tag = 'Head';
    else if (name === 'G4' || (name === 'C3' && minMidi < 40)) tag = 'Mix';
    else if (name === 'C4' || (name === 'A2' && minMidi < 38)) tag = 'Chest';
    keys.push({ name, isBlack, midi: m, tag });
  }

  return keys;
});

const laneHeightPct = computed(() => 100 / Math.max(1, activeKeys16.value.length));

function getBlobRow(blob) {
  const keys = activeKeys16.value;
  const maxMidi = keys[0]?.midi || 72;
  const maxRow = Math.max(0, keys.length - 1);
  const midi = blob.midi != null ? blob.midi : noteNameToMidi(blob.note);
  return Math.max(0, Math.min(maxRow, maxMidi - midi));
}

// Dynamic Note Blobs from Real Session Data (Proportional Width & Overlap-Free per Row)
const dynamicNoteBlobs = computed(() => {
  let rawList = [];
  if (Array.isArray(reportData.value.notes) && reportData.value.notes.length > 0) {
    rawList = reportData.value.notes;
  } else if (reportData.value.piano_roll_data) {
    try {
      const parsed = JSON.parse(reportData.value.piano_roll_data);
      if (Array.isArray(parsed)) rawList = parsed;
    } catch {}
  }

  const dur = Math.max(0.5, totalDuration.value);
  const keys = activeKeys16.value;
  const maxMidi = keys[0]?.midi || 72;
  const maxRow = Math.max(0, keys.length - 1);

  if (rawList.length === 0) return [];

  const normalized = rawList
    .map((n, i) => {
      const start = Math.max(
        0,
        Number(n.startTime != null ? n.startTime : (n.start != null ? n.start : (i * (dur / Math.max(1, rawList.length)))))
      );
      const nDur = Math.max(
        0.08,
        Number(n.duration != null ? n.duration : (n.dur != null ? n.dur : 0.4))
      );
      const midi = n.midiNote != null ? Number(n.midiNote) : (n.midi != null ? Number(n.midi) : (n.note ? noteNameToMidi(n.note) : 60));
      const rowIdx = Math.max(0, Math.min(maxRow, maxMidi - midi));
      const cents = n.cents != null ? Number(n.cents) : 0;
      const leftPct = Math.min(98.5, Math.max(0, (start / dur) * 100));
      const rawWidthPct = Math.min(100 - leftPct, Math.max(1.2, (nDur / dur) * 100));
      return {
        id: `blob-${i}`,
        note: n.note || midiToNoteName(midi),
        midi,
        rowIdx,
        start,
        dur: nDur,
        cents,
        leftPct,
        widthPct: rawWidthPct,
        register: n.register || (midi >= 67 ? 'Mixed' : 'Chest'),
      };
    })
    .sort((a, b) => a.start - b.start);

  // Prevent horizontal overlap between consecutive notes on the exact same pitch row
  const lastByRow = new Map();
  for (const blob of normalized) {
    const prev = lastByRow.get(blob.rowIdx);
    if (prev) {
      const gapPct = 0.35;
      if (prev.leftPct + prev.widthPct > blob.leftPct - gapPct) {
        prev.widthPct = Math.max(0.8, blob.leftPct - prev.leftPct - gapPct);
      }
    }
    lastByRow.set(blob.rowIdx, blob);
  }

  return normalized;
});

// Dynamic Anomalies List
const dynamicAnomalies = computed(() => {
  let list = [];
  const raw = reportData.value.anomalies;
  if (Array.isArray(raw) && raw.length > 0) {
    list = raw;
  } else if (typeof raw === 'string' && raw) {
    try {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) list = parsed;
    } catch {}
  }

  const hasRealBlobs = dynamicNoteBlobs.value && dynamicNoteBlobs.value.length > 0;
  if (hasRealBlobs && list.length === 0) {
    const rawDeviants = dynamicNoteBlobs.value
      .filter(b => Math.abs(b.cents) > 20)
      .sort((a, b) => a.start - b.start);

    if (rawDeviants.length > 0) {
      const clustered = [];
      for (const d of rawDeviants) {
        if (clustered.length === 0) {
          clustered.push({ ...d });
        } else {
          const last = clustered[clustered.length - 1];
          const lastEnd = last.start + (last.dur || 0.1);
          const gap = d.start - lastEnd;
          if (gap < 0.25 && (last.note === d.note || (d.start - last.start < 0.45))) {
            if ((d.dur || 0) > (last.dur || 0) || Math.abs(d.cents) > Math.abs(last.cents)) {
              clustered[clustered.length - 1] = { ...d };
            }
          } else {
            clustered.push({ ...d });
          }
        }
      }

      list = clustered.map(b => ({
        timestamp: b.start,
        note: b.note,
        cents: b.cents,
        type: b.cents < 0 ? 'flat' : 'sharp',
        desc: b.cents < 0
          ? `Pitch melorot ${Math.abs(Math.round(b.cents))} sen pada nada ${b.note} akibat pelepasan nafas diafragma mendadak.`
          : `Pitch melambung ${Math.round(b.cents)} sen pada nada ${b.note} melebihi target akibat penekanan pita suara berlebih.`
      }));
    }
  }

  return list.map((item, idx) => ({
    id: idx,
    timestamp: item.timestamp ?? item.start ?? 0,
    timeDisplay: formatTimePrecise(item.timestamp ?? item.start ?? 0).slice(0, 7),
    note: item.note || 'C4',
    cents: item.cents != null ? Math.round(Number(item.cents) * 10) / 10 : 0,
    type: item.type || (Number(item.cents) < 0 ? 'flat' : 'sharp'),
    desc: item.desc || item.feedback || 'Deviasi intonasi nada di luar batas toleransi aman ±20 sen.'
  }));
});

const filteredAnomalies = computed(() => {
  if (activeFilter.value === 'flat') {
    return dynamicAnomalies.value.filter(a => a.cents < 0 || a.type === 'flat');
  }
  if (activeFilter.value === 'sharp') {
    return dynamicAnomalies.value.filter(a => a.cents > 0 || a.type === 'sharp');
  }
  return dynamicAnomalies.value;
});

const allCount = computed(() => dynamicAnomalies.value.length);
const flatCount = computed(() => dynamicAnomalies.value.filter(a => a.cents < 0 || a.type === 'flat').length);
const sharpCount = computed(() => dynamicAnomalies.value.filter(a => a.cents > 0 || a.type === 'sharp').length);

// Audio & Scrubber State
const isPlayingAudio = ref(false);
const playbackCurrentTime = ref(0);
let timer = null;
let realAudio = null;

const playheadPercent = computed(() => {
  const dur = Math.max(1, totalDuration.value);
  return Math.min(100, Math.max(0, (playbackCurrentTime.value / dur) * 100));
});

function isBlobActive(blob) {
  const t = playbackCurrentTime.value;
  return t >= blob.start && t <= (blob.start + blob.dur);
}

function isCueActive(cue) {
  const t = playbackCurrentTime.value;
  return Math.abs(t - cue.timestamp) <= 1.2;
}

// 64 Real Dynamic PCM Bar Heights from acoustic_meta.waveform_peaks or decoded audio
const dynamicPcmBars = computed(() => {
  const metaPeaks = acousticMeta.value?.waveform_peaks;
  if (Array.isArray(metaPeaks) && metaPeaks.length > 0) {
    return metaPeaks.slice(0, 64).map((p) => Math.max(4, Math.min(28, Math.round(Number(p) * 28))));
  }
  if (decodedWaveformBars.value.length > 0) {
    return decodedWaveformBars.value.slice(0, 64).map((p) => Math.max(4, Math.min(28, Math.round(Number(p) * 28))));
  }
  return Array.from({ length: 64 }, () => 4);
});

let currentSessionAudioBlob = null;

async function initRealAudio() {
  if (realAudio) {
    try {
      realAudio.pause();
      realAudio = null;
    } catch (e) {}
  }

  hasPlayableAudio.value = false;
  audioPlaybackNotice.value = '';
  currentSessionAudioBlob = null;
  let audioSrc = null;

  // 1. Session-exact IndexedDB take blob
  try {
    const sid = sessionId.value || route.query.session_id || route.query.id;
    if (sid) {
      const dbBlob = await getAudioTake(String(sid));
      if (dbBlob instanceof Blob) {
        currentSessionAudioBlob = dbBlob;
        audioSrc = URL.createObjectURL(dbBlob);
      }
    }
  } catch (e) {}

  // 2. Server audio_url (keep relative /api/... path so Nginx & Vite proxy handle it)
  if (!audioSrc && reportData.value.audio_url) {
    audioSrc = getAuthenticatedAudioUrl(reportData.value.audio_url);
  }

  // 3. In-memory Blob ONLY if it belongs to this exact report ID
  if (
    !audioSrc &&
    window.__VS_LAST_RECORDED_AUDIO_BLOB__ instanceof Blob &&
    (!reportData.value.id || String(window.__VS_LAST_REPORT_ID__) === String(sessionId.value))
  ) {
    currentSessionAudioBlob = window.__VS_LAST_RECORDED_AUDIO_BLOB__;
    audioSrc = URL.createObjectURL(currentSessionAudioBlob);
  }

  if (audioSrc) {
    try {
      realAudio = new Audio(audioSrc);
      realAudio.preload = 'auto';
      hasPlayableAudio.value = true;
      realAudio.addEventListener('ended', () => {
        pauseAudio();
        playbackCurrentTime.value = 0;
      });
      realAudio.addEventListener('timeupdate', () => {
        if (realAudio && !realAudio.paused) {
          playbackCurrentTime.value = realAudio.currentTime;
        }
      });
      realAudio.addEventListener('error', () => {
        hasPlayableAudio.value = false;
        audioPlaybackNotice.value = 'Berkas audio rekaman tidak dapat dimuat.';
      });
      if (!acousticMeta.value?.waveform_peaks?.length && currentSessionAudioBlob) {
        decodeBlobToAudioBuffer(currentSessionAudioBlob)
          .then((buf) => {
            decodedWaveformBars.value = extractWaveformPeaks(buf, 64);
          })
          .catch(() => {});
      }
    } catch (err) {
      console.warn('[VocalSense] Error initializing Audio element:', err);
      realAudio = null;
      hasPlayableAudio.value = false;
    }
  } else {
    audioPlaybackNotice.value = 'Audio rekaman tidak tersedia untuk sesi ini.';
  }
}

function toggleAudioPlayback() {
  if (isPlayingAudio.value) {
    pauseAudio();
  } else {
    playAudio();
  }
}

async function playAudio() {
  if (timer) clearInterval(timer);
  if (!realAudio) {
    await initRealAudio();
  }
  if (!realAudio || !hasPlayableAudio.value) {
    isPlayingAudio.value = false;
    audioPlaybackNotice.value = 'Berkas audio rekaman tidak tersedia untuk sesi ini.';
    return;
  }

  isPlayingAudio.value = true;
  if (playbackCurrentTime.value >= totalDuration.value && totalDuration.value > 0) {
    playbackCurrentTime.value = 0;
  }

  try {
    realAudio.currentTime = playbackCurrentTime.value;
    await realAudio.play();
  } catch (e) {
    console.warn('[VocalSense] Real audio playback failed:', e);
    isPlayingAudio.value = false;
    audioPlaybackNotice.value = 'Gagal memutar berkas audio.';
    return;
  }

  timer = setInterval(() => {
    if (realAudio && !realAudio.paused) {
      playbackCurrentTime.value = realAudio.currentTime;
      if (realAudio.ended) {
        pauseAudio();
        playbackCurrentTime.value = 0;
      }
    }
  }, 40);
}

function pauseAudio() {
  if (realAudio) {
    try { realAudio.pause(); } catch (e) {}
  }
  if (timer) clearInterval(timer);
  timer = null;
  isPlayingAudio.value = false;
}

function seekToTime(sec) {
  const dur = Math.max(1, totalDuration.value);
  const target = Math.max(0, Math.min(dur, sec));
  playbackCurrentTime.value = target;
  if (realAudio) {
    try { realAudio.currentTime = target; } catch (e) {}
  }
  if (!isPlayingAudio.value) {
    playAudio();
  }
}

function handleCanvasSeek(e) {
  const container = e.currentTarget;
  if (!container) return;
  const rect = container.getBoundingClientRect();
  const clickX = e.clientX - rect.left;
  const ratio = Math.max(0, Math.min(1, clickX / rect.width));
  seekToTime(ratio * totalDuration.value);
}

function formatTimePrecise(sec) {
  const s = Math.max(0, sec || 0);
  const m = Math.floor(s / 60);
  const r = (s % 60).toFixed(3);
  const [secPart, msPart] = r.split('.');
  return `${String(m).padStart(2, '0')}:${String(secPart).padStart(2, '0')}.${msPart || '000'}`;
}

// Targeted drills dynamically derived from actual report recommendations, anomalies, and weakest pillar
const targetedDrills = computed(() => {
  const list = [];

  // 1. Primary drill from the clicked/detected pitch anomaly
  const primaryAnomaly = selectedDrillAnomaly.value || dynamicAnomalies.value[0] || null;
  if (primaryAnomaly) {
    const note = primaryAnomaly.note || selectedDrillNote.value || 'nada target';
    const cents = Number(primaryAnomaly.cents || 0);
    const direction = cents < 0 ? 'Melorot (Flat)' : 'Terlalu Tinggi (Sharp)';
    const devLabel = cents !== 0 ? `${cents > 0 ? '+' : ''}${cents} sen` : 'Deviasi terdeteksi';
    list.push({
      id: `anomaly-${note}`,
      heading: `Koreksi Pitch ${direction} pada ${note}`,
      meta: `${devLabel} (${primaryAnomaly.timeDisplay || 'Sesi ini'})`,
      moduleTitle: cents < 0 ? 'Arpeggio Pentatonik C-Mayor' : 'Tangga Nada Diatonik Mayor',
      description: primaryAnomaly.suggestion || `Fokus menstabilkan frekuensi F0 pada nada ${note} dengan metode Listen-then-Sing bertahap.`,
      studioRoute: cents < 0 ? '/studio?drill=c-maj-arpeggio' : '/studio?drill=diatonic-major-scale',
    });
  }

  // 2. Backend DSP/AI recommendations if present
  let rawRecs = reportData.value.recommendations;
  if (typeof rawRecs === 'string') {
    try {
      rawRecs = JSON.parse(rawRecs);
    } catch {
      rawRecs = [];
    }
  }
  if (Array.isArray(rawRecs)) {
    for (const rec of rawRecs) {
      if (list.length >= 2) break;
      if (rec && typeof rec === 'object' && rec.title && !(rec.description || '').includes('G4 ke C5')) {
        list.push({
          id: `rec-${list.length}`,
          heading: rec.title,
          meta: rec.duration || 'Rekomendasi DSP',
          moduleTitle: rec.drill || rec.category || 'Modul Studio Terarah',
          description: rec.description || rec.desc || 'Ikuti latihan terarah berdasarkan hasil analisis akustik sesi ini.',
          studioRoute: '/studio?catalog=1',
        });
      }
    }
  }

  // 3. Fill remaining slot with the actual lowest-scoring pillar from this session
  if (list.length < 2) {
    const pillars = [
      { key: 'pitch', label: 'Akurasi Nada', score: pitchAccuracy.value, module: 'Arpeggio Pentatonik C-Mayor', desc: 'Latih ketepatan target interval dengan panduan piano roll real-time.', route: '/studio?drill=c-maj-arpeggio' },
      { key: 'stability', label: 'Stabilitas Nada', score: pitchStability.value, module: 'Tangga Nada Diatonik Mayor', desc: 'Kurangi fluktuasi jitter pada nada panjang dengan tahanan nada merata.', route: '/studio?drill=diatonic-major-scale' },
      { key: 'vibrato', label: 'Kontrol Vibrato', score: vibratoQuality.value, module: 'Skala Pentatonik Blues dan Slur', desc: 'Seimbangkan modulasi vibrato di rentang alami 5-7 Hz tanpa tegangan rahang.', route: '/studio?drill=blues-pentatonic' },
      { key: 'breath', label: 'Dukungan Napas', score: breathSupport.value, module: 'Kelincahan Staccato 1 Oktaf', desc: 'Stabilkan aliran udara diafragma agar volume dan intonasi tidak drop di akhir frasa.', route: '/studio?drill=staccato-agility' },
      { key: 'resonance', label: 'Resonansi Vokal', score: resonance.value, module: 'Interval Lompatan Oktaf', desc: 'Haluskan transisi resonansi chest menuju head voice tanpa lonjakan tekanan laring.', route: '/studio?drill=octave-leap' },
    ].sort((a, b) => a.score - b.score);

    const weakest = pillars[0];
    list.push({
      id: `pillar-${weakest.key}`,
      heading: `Penguatan ${weakest.label}`,
      meta: `Skor sesi: ${weakest.score}%`,
      moduleTitle: weakest.module,
      description: weakest.desc,
      studioRoute: weakest.route,
    });
  }

  return list;
});

function openTargetedDrill(item) {
  selectedDrillAnomaly.value = item || null;
  selectedDrillNote.value = item?.note || '';
  showTargetedDrillModal.value = true;
}

function triggerPrint() {
  window.print();
}

async function exportAudioWav() {
  exportStatusMsg.value = '';
  try {
    let sourceBlob = currentSessionAudioBlob;
    if (!sourceBlob && sessionId.value) {
      sourceBlob = await getAudioTake(String(sessionId.value));
    }
    if (!sourceBlob && reportData.value.audio_url) {
      const res = await fetch(getAuthenticatedAudioUrl(reportData.value.audio_url));
      if (res.ok) {
        sourceBlob = await res.blob();
      }
    }
    if (!sourceBlob) {
      exportStatusMsg.value = 'Berkas audio asli tidak tersedia untuk diekspor ke WAV.';
      return;
    }
    const audioBuffer = await decodeBlobToAudioBuffer(sourceBlob);
    const wavBlob = sliceAudioBufferToWavBlob(audioBuffer, 0, audioBuffer.duration);
    const url = URL.createObjectURL(wavBlob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `VocalSense_Take_${sessionId.value}.wav`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  } catch (err) {
    exportStatusMsg.value = err?.message || 'Gagal mengekspor audio WAV.';
  }
}

async function exportMidi() {
  exportStatusMsg.value = '';
  if (!sessionId.value || !isCloudVerified.value) {
    exportStatusMsg.value = 'Ekspor MIDI memerlukan rapor yang tersimpan di server.';
    return;
  }
  try {
    const midiBlob = await api.downloadReportMidi(sessionId.value);
    const url = URL.createObjectURL(midiBlob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `VocalSense_MIDI_${sessionId.value}.mid`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  } catch (err) {
    exportStatusMsg.value = err?.message || 'Gagal mengunduh berkas MIDI.';
  }
}

function exportJson() {
  const data = {
    session_id: sessionId.value,
    score: displayedScore.value,
    fach: vocalFachDisplay.value,
    duration: totalDuration.value,
    pillars: {
      pitch_accuracy: pitchAccuracy.value,
      stability: pitchStability.value,
      vibrato: vibratoQuality.value,
      breath_support: breathSupport.value,
      resonance: resonance.value
    },
    acoustic_meta: acousticMeta.value,
    piano_roll: dynamicNoteBlobs.value,
    anomalies: dynamicAnomalies.value
  };
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `VocalSense_Data_${sessionId.value}.json`;
  a.click();
  URL.revokeObjectURL(url);
}

function reRecord() {
  router.push('/studio');
}

// Real Session Data Loader
async function loadSession() {
  token.value = localStorage.getItem('vs_token');
  user.value = JSON.parse(localStorage.getItem('vs_user') || 'null');

  // Strict Private Access: User MUST be logged in to view reports!
  if (!isLoggedIn.value) {
    router.replace({ path: '/login', query: { redirect: route.fullPath } });
    return;
  }

  const qId = route.query.session_id || route.query.id;
  const qError = route.query.error;

  // Handle Error State (Screen_Report_11_Error_TooShort)
  if (qError === 'too_short') {
    isErrorState.value = true;
    hasSessionData.value = false;
    sessionId.value = '01';
    return;
  }

  isErrorState.value = false;
  isCloudVerified.value = false;

  // When visiting /report without session_id/id parameter, fetch the latest cloud report first
  // so opening /report from a different browser or device automatically stays in sync.
  if (!qId) {
    try {
      const list = await api.getReports();
      const reports = Array.isArray(list) ? list : (list?.reports || []);
      if (reports.length > 0 && reports[0]?.id != null) {
        let latest = reports[0];
        try {
          const full = await api.getReport(latest.id);
          if (full && (full.id != null || full.overall_score != null)) {
            latest = full;
          }
        } catch {}
        reportData.value = latest;
        sessionId.value = String(latest.id);
        hasSessionData.value = true;
        isCloudVerified.value = true;
        try {
          localStorage.setItem('vs_last_report', JSON.stringify(latest));
        } catch {}
        await initRealAudio();
        return;
      }
    } catch (err) {
      console.warn('[VocalSense] Cloud latest report fetch failed, falling back to local cache:', err);
    }

    const raw = localStorage.getItem('vs_last_report');
    if (raw) {
      try {
        const parsed = JSON.parse(raw);
        const matchesUser = !parsed?.user_id || !user.value?.id || String(parsed.user_id) === String(user.value.id);
        if (matchesUser && parsed && (parsed.id != null || parsed.overall_score != null)) {
          reportData.value = parsed;
          sessionId.value = String(parsed.id || '01');
          hasSessionData.value = true;
          isCloudVerified.value = !!parsed.id && !String(parsed.id).startsWith('local_');
          await initRealAudio();
          return;
        }
      } catch {}
    }
    hasSessionData.value = false;
    sessionId.value = null;
    reportData.value = {};
    return;
  }

  sessionId.value = String(qId);

  // 1. Try API if ID is provided (Private authenticated request)
  try {
    const data = await api.getReport(qId);
    if (data && (data.id != null || data.overall_score != null)) {
      reportData.value = data;
      hasSessionData.value = true;
      isCloudVerified.value = true;
      await initRealAudio();
      return;
    }
  } catch (err) {
    console.warn('[VocalSense] Report fetch error:', err);
    if (err.status === 403 || (err.message && err.message.includes('403'))) {
      alert('Akses ditolak: Anda hanya dapat melihat rapor vokal milik akun Anda sendiri.');
    }
  }

  // 2. Check localStorage vs_last_report
  try {
    const raw = localStorage.getItem('vs_last_report');
    if (raw) {
      const parsed = JSON.parse(raw);
      if (String(parsed.id) === String(qId)) {
        reportData.value = parsed;
        hasSessionData.value = true;
        await initRealAudio();
        return;
      }
    }
  } catch {}

  // If ID not found or unauthorized
  hasSessionData.value = false;
}

watch(() => [route.query.session_id, route.query.id, route.query.error], async () => {
  await loadSession();
  await initRealAudio();
});

onMounted(async () => {
  window.addEventListener('auth-change', syncAuth);
  window.addEventListener('storage', syncAuth);
  await loadSession();
  await initRealAudio();
});

onUnmounted(() => {
  window.removeEventListener('auth-change', syncAuth);
  window.removeEventListener('storage', syncAuth);
  if (timer) clearInterval(timer);
  if (realAudio) {
    try { realAudio.pause(); } catch (e) {}
    realAudio = null;
  }
});
</script>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.15s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
