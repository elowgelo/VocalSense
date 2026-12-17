<template>
  <div class="min-h-screen lg:h-screen lg:max-h-screen bg-[#0E0E0D] text-white flex flex-col p-2.5 sm:p-3 select-none font-sans overflow-y-auto lg:overflow-hidden">
    <!-- Main Studio Chassis (Full-bleed DAW, fills 100% of screen height) -->
    <div class="w-full h-full flex flex-col justify-start flex-1 min-h-0 gap-2.5 overflow-visible lg:overflow-hidden">
      <!-- ======================================================== -->
      <!-- 1. TOP STUDIO UTILITY BAR (FigCraft Exact 1:1)           -->
      <!-- ======================================================== -->
      <header class="h-[42px] bg-[#141413] border border-[#282824] rounded-[8px] px-2.5 sm:px-3.5 flex items-center justify-between gap-2 shrink-0 shadow-sm">
        <!-- Top Left Nav -->
        <div class="flex items-center gap-2 sm:gap-3 min-w-0">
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
            <span class="hidden md:block w-[1px] h-3 bg-[#282824] shrink-0"></span>
            <span class="hidden md:inline text-[11px] text-[#A1A1AA] font-medium truncate">{{ studioMode === 'daw' ? (activeDrill ? `Solfeggio: ${activeDrill.title}` : currentSessionLabel) : 'Katalog Pelatihan Solfeggio' }}</span>
          </div>
        </div>

        <!-- Top Right Profile / Login Action -->
        <div class="flex items-center gap-2 sm:gap-3 shrink-0">
          <!-- Status Indicator -->
          <div v-if="studioMode === 'solfeggio'" class="flex items-center gap-1.5 text-xs text-[#D5FF40] font-semibold">
            <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40]"></span>
            <span>Pilih Latihan</span>
          </div>
          <div v-else class="flex items-center gap-1.5 text-xs">
            <span
              class="w-1.5 h-1.5 rounded-full"
              :class="drillPhase ==='listen'?'bg-[#D5FF40] animate-pulse': (drillPhase ==='sing'|| isRecording ?'bg-[#EF4444] animate-pulse': (drillPhase ==='summary'?'bg-[#10B981]': (isAnalyzing ?'bg-[#38BDF8] animate-pulse':'bg-[#A1A1AA]')))"
            ></span>
            <span :class="drillPhase === 'sing' || isRecording ? 'text-[#EF4444] font-semibold' : (drillPhase === 'listen' ? 'text-[#D5FF40] font-semibold' : (drillPhase === 'summary' ? 'text-[#10B981] font-semibold' : (isAnalyzing ? 'text-[#38BDF8] font-semibold' : 'text-[#A1A1AA] font-medium')))">
              {{ drillPhase === 'listen' ? 'Fase 1: Dengar' : (drillPhase === 'sing' ? 'Fase 2: Bernyanyi' : (drillPhase === 'summary' ? 'Evaluasi Selesai' : (isRecording ? 'Merekam' : (isAnalyzing ? 'Menganalisis...' : 'Siaga')))) }}
            </span>
          </div>

          <!-- Free Trial Quota Indicator Badge -->
          <router-link
            v-if="isLoggedIn && isFreeUser"
            to="/billing"
            class="hidden sm:inline-flex items-center gap-1.5 px-2 py-0.5 rounded-[4px] border text-[10px] font-semibold transition-colors cursor-pointer"
            :class="isFreeQuotaExhausted ? 'bg-[#2A0E0E] border-[#EF4444]/60 text-[#FCA5A5]' : 'bg-[#1F2605] border-[#3A4D0F] text-[#D5FF40]'"
            :title="isFreeQuotaExhausted ? 'Batas Free Trial habis. Klik untuk upgrade ke Pro Studio.' : `Tersisa ${freeTakesRemaining} dari 3x kuota rekaman gratis. Klik untuk upgrade.`"
          >
            <span class="w-1.5 h-1.5 rounded-full" :class="isFreeQuotaExhausted ? 'bg-[#EF4444]' : 'bg-[#D5FF40]'"></span>
            <span>Free Trial: {{ freeTakesRemaining }}/3</span>
          </router-link>

          <div class="w-[1px] h-3.5 bg-[#282824]"></div>

          <!-- Logged in: Profile Avatar; Not Logged In: "Masuk" Button -->
          <router-link
            v-if="isLoggedIn"
            to="/profile"
            class="w-7 h-7 rounded-full bg-[#282824] border border-[#3F3F3E] hover:border-[#D5FF40] flex items-center justify-center text-[10px] font-semibold text-[#D5FF40] transition-colors cursor-pointer shadow-sm overflow-hidden"
            :title="`Profil: ${currentUserName} (${currentUserTier})`"
          >
            <UserAvatar :src="currentUserAvatar" :alt="currentUserName || 'Vokalis'" :initials="currentUserInitials" img-class="w-full h-full object-cover rounded-full" />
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
      <!-- 2. JAKOB DAW TRANSPORT BAR (FigCraft Exact 1:1)          -->
      <!-- ======================================================== -->
      <div v-if="studioMode === 'daw'" class="min-h-[48px] py-2 xl:py-0 xl:h-[48px] bg-[#141413] border border-[#282824] rounded-[8px] px-2.5 sm:px-3.5 flex flex-col xl:flex-row xl:items-center xl:justify-between shrink-0 gap-2 xl:gap-3 shadow-sm mt-2.5">
        <!-- Transport Controls Row (on desktop sits inline on the left) -->
        <div class="flex flex-wrap xl:flex-nowrap items-center justify-between xl:justify-start gap-2 min-w-0">
          <div class="flex items-center gap-1.5 sm:gap-2 shrink-0">
            <!-- Rewind Button (32x32) -->
            <button
              type="button"
              class="w-8 h-8 rounded-[6px] bg-[#0A0A09] border border-[#282824] hover:border-[#3E520A] hover:text-[#D5FF40] focus-visible:ring-2 focus-visible:ring-[#D5FF40] focus-visible:outline-none flex items-center justify-center text-[#C4C7BA] transition-colors cursor-pointer"
              @click="rewindSession"
              title="Kembali ke 00:00 [0 / Enter]"
              aria-label="Kembali ke 00:00 (Shortcut: 0 atau Enter)"
            >
              <span class="material-symbols-rounded text-[18px]">fast_rewind</span>
            </button>

            <!-- Play Button (32x32) -->
            <button
              type="button"
              class="w-8 h-8 rounded-[6px] bg-[#0A0A09] border border-[#282824] hover:border-[#3E520A] hover:text-[#D5FF40] focus-visible:ring-2 focus-visible:ring-[#D5FF40] focus-visible:outline-none flex items-center justify-center text-[#C4C7BA] transition-colors cursor-pointer"
              @click="togglePlay"
              :title="isPlaying ? 'Jeda [Space]' : 'Putar [Space]'"
              :aria-label="isPlaying ? 'Jeda (Shortcut: Space)' : 'Putar (Shortcut: Space)'"
            >
              <span v-if="!isPlaying" class="material-symbols-rounded text-[18px]">play_arrow</span>
              <span v-else class="material-symbols-rounded text-[18px]">pause</span>
            </button>

            <!-- Record Button (78x32, Red Border, Red Dot, Zero Pill) -->
            <button
              type="button"
              class="h-8 px-3 rounded-[6px] flex items-center gap-2 text-xs font-semibold cursor-pointer transition-[background-color,border-color,color,transform] active:scale-95 focus-visible:ring-2 focus-visible:ring-[#D5FF40] focus-visible:outline-none whitespace-nowrap"
              :class="isRecording
                ?'bg-[#EF4444] text-white border border-[#EF4444]'
                : 'bg-[#191917] text-[#EF4444] border border-[#EF4444] hover:bg-[#240A0A]'"
              @click="toggleRecord"
              :title="isRecording ? 'Berhenti Rekam [R]' : 'Mulai Rekam [R]'"
              :aria-label="isRecording ? 'Berhenti Rekam (Shortcut: R)' : 'Mulai Rekam (Shortcut: R)'"
            >
              <span
                class="w-2 h-2 rounded-full"
                :class="isRecording ?'bg-white rounded-[2px]':'bg-[#EF4444]'"
              ></span>
              <span>{{ isRecording ? 'Berhenti' : 'Rekam' }}</span>
            </button>

            <!-- Upload Audio Button (FR-009) -->
            <input
              ref="audioUploadInputRef"
              type="file"
              accept=".wav,.mp3,.m4a,.webm,.ogg,audio/*"
              class="hidden"
              @change="handleAudioFileUpload"
            />
            <button
              type="button"
              class="h-8 px-2.5 sm:px-3 rounded-[6px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40] text-[#D4D4D8] hover:text-[#D5FF40] focus-visible:ring-2 focus-visible:ring-[#D5FF40] focus-visible:outline-none flex items-center gap-1.5 text-xs font-semibold whitespace-nowrap shrink-0 cursor-pointer transition-colors"
              @click="triggerAudioUpload"
              :disabled="isRecording || isAnalyzing"
              title="Unggah Berkas Audio (.wav, .mp3, .m4a, max 25MB)"
            >
              <span class="material-symbols-rounded text-[16px]">upload_file</span>
              <span class="hidden sm:inline">Unggah Audio</span>
            </button>

            <!-- Loop Button (32x32) -->
            <button
              type="button"
              class="w-8 h-8 rounded-[6px] border flex items-center justify-center transition-colors cursor-pointer focus-visible:ring-2 focus-visible:ring-[#D5FF40] focus-visible:outline-none"
              :class="isLoopActive
                ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]'
                : 'bg-[#0A0A09] border-[#282824] text-[#A1A1AA] hover:text-white'"
              @click="isLoopActive = !isLoopActive"
              title="Loop"
            >
              <span class="material-symbols-rounded text-[18px]">repeat</span>
            </button>
          </div>

          <!-- LCD Time Counter (Desktop inline here; on mobile shown in Row 2 alongside Metronome) -->
          <div
            class="hidden xl:flex items-center gap-2 px-3 py-1.5 rounded-[6px] bg-[#0A0A09] border transition-colors whitespace-nowrap shrink-0"
            :class="isNearFreeLimit ? 'border-[#F59E0B]' : 'border-[#282824]'"
          >
            <span class="text-xs font-bold font-mono text-[#D5FF40] tabular-nums">
              {{ formattedTime }}
            </span>
            <span class="text-[#3E3E3E]">|</span>
            <span class="text-xs font-semibold text-[#E4E4E7] tabular-nums">
              Bar <span class="font-mono">{{ currentBar.toString().padStart(2, '0') }}.{{ currentBeat.toString().padStart(2, '0') }}</span>
            </span>
            <span
              v-if="isNearFreeLimit"
              class="ml-1 px-1.5 py-0.5 rounded-[4px] bg-[#24180A] border border-[#F59E0B] text-[#F59E0B] text-[10px] font-bold"
            >
              Sisa {{ freeRemainingSecs }}s
            </span>
          </div>
        </div>

        <!-- Transport Row 2 (Mobile/Tablet: LCD Left + Metronome Right; Desktop: Right Settings Dock) -->
        <div class="flex flex-wrap items-center justify-between xl:justify-end gap-2 shrink-0">
          <!-- Mobile/Tablet LCD Time Counter -->
          <div
            class="flex xl:hidden items-center gap-2 px-2.5 py-1.5 rounded-[6px] bg-[#0A0A09] border transition-colors whitespace-nowrap shrink-0"
            :class="isNearFreeLimit ? 'border-[#F59E0B]' : 'border-[#282824]'"
          >
            <span class="text-xs font-bold font-mono text-[#D5FF40] tabular-nums">
              {{ formattedTime }}
            </span>
            <span class="text-[#3E3E3E]">|</span>
            <span class="text-xs font-semibold text-[#E4E4E7] tabular-nums">
              Bar <span class="font-mono">{{ currentBar.toString().padStart(2, '0') }}.{{ currentBeat.toString().padStart(2, '0') }}</span>
            </span>
            <span
              v-if="isNearFreeLimit"
              class="ml-1 px-1.5 py-0.5 rounded-[4px] bg-[#24180A] border border-[#F59E0B] text-[#F59E0B] text-[10px] font-bold"
            >
              Sisa {{ freeRemainingSecs }}s
            </span>
          </div>

          <div class="flex items-center gap-1.5 sm:gap-2 shrink-0">
            <!-- 1. Music Props Display (172x32, bg #191917, border #282824) -->
            <div class="hidden sm:flex items-center gap-2.5 px-3 py-1.5 rounded-[6px] bg-[#191917] border border-[#282824] text-xs font-medium whitespace-nowrap">
              <span class="text-white font-semibold"><span class="font-mono tabular-nums">{{ activeDrill?.tempo || 80 }}</span> BPM</span>
              <span class="w-[1px] h-3 bg-[#282824]"></span>
              <span class="text-white font-semibold">C Mayor</span>
              <span class="w-[1px] h-3 bg-[#282824]"></span>
              <span class="text-[#A1A1AA] font-mono tabular-nums">4/4</span>
            </div>

            <!-- 2. Metronome Control (120x32, FigCraft text is ALWAYS #D5FF40 Lime) -->
            <button
              type="button"
              class="h-8 px-2.5 sm:px-3 rounded-[6px] bg-[#191917] border border-[#282824] flex items-center gap-2 text-xs font-semibold text-[#D5FF40] whitespace-nowrap shrink-0 cursor-pointer hover:border-[#3E520A] transition-colors"
              @click="toggleMetronome"
              title="Metronom"
            >
              <span>Metronom</span>
              <div class="flex items-center gap-1">
                <span
                  v-for="b in 4"
                  :key="b"
                  class="w-1.5 h-1.5 rounded-full transition-colors"
                  :class="isMetronomeActive && currentBeat === b ? 'bg-[#D5FF40] scale-125' : 'bg-[#3F3F3E]'"
                ></span>
              </div>
            </button>

            <!-- 3. Monitor Control (102x32, bg #191917, border #282824, Poppins) -->
            <div class="hidden lg:flex items-center px-3 py-1.5 rounded-[6px] bg-[#191917] border border-[#282824] text-xs font-medium text-[#A1A1AA] whitespace-nowrap">
              Monitor: 0.0 dB
            </div>
          </div>
        </div>
      </div>

      <!-- Mic Disconnected Notice (FigCraft Screen_Studio_06) -->
      <div v-if="micDisconnected" class="min-h-9 py-1.5 px-3 rounded-[6px] bg-[#221212] border border-[#EF4444]/30 flex flex-wrap items-center justify-between gap-2 text-xs text-red-200 mt-2 shrink-0">
        <div class="flex items-center gap-2">
          <span class="w-2 h-2 rounded-full bg-[#EF4444]"></span>
          <span>Mikrofon terputus atau izin akses mikrofon belum diaktifkan pada browser.</span>
        </div>
        <div class="flex items-center gap-2">
          <button type="button" @click="showMicPermissionModal = true" class="inline-flex items-center gap-1 text-[#D5FF40] hover:underline font-semibold text-[11px] cursor-pointer">
            <span>Panduan Buka Blokir</span>
            <span class="material-symbols-rounded text-[14px]">arrow_forward</span>
          </button>
          <button type="button" @click="retryMicConnection" class="text-white hover:text-[#D5FF40] font-semibold text-[11px] cursor-pointer">
            Coba Ulang
          </button>
        </div>
      </div>

      <!-- Error / Quota / Silence Banner -->
      <div v-if="quotaError || analysisErrorBanner" class="px-3 py-2 rounded-[6px] bg-[#221212] border border-[#EF4444]/40 flex items-center justify-between text-xs text-red-200 mt-2 shrink-0 gap-3">
        <div class="flex items-center gap-2 min-w-0">
          <span class="w-2 h-2 rounded-full bg-[#EF4444] shrink-0"></span>
          <span class="truncate">{{ quotaError || analysisErrorBanner }}</span>
        </div>
        <button type="button" @click="quotaError = null; analysisErrorBanner = null" class="inline-flex items-center gap-1 text-[#A1A1AA] hover:text-white text-[11px] font-semibold shrink-0 cursor-pointer">
          <span>Tutup</span>
          <span class="material-symbols-rounded text-[14px]">close</span>
        </button>
      </div>

      <!-- Active Solfeggio Drill Phase Banner (FigCraft Screen_Studio_09 / 10 / 11 / 12) -->
      <div v-if="activeDrill && drillPhase" class="min-h-[42px] px-4 py-1.5 rounded-[6px] flex flex-wrap items-center justify-between gap-2 text-xs font-semibold shrink-0 mt-2" :class="drillPhase === 'listen' ? 'bg-[#1A2204] border border-[#3E520A] text-[#D5FF40]' : (drillPhase === 'sing' ? 'bg-[#221212] border border-[#EF4444]/40 text-[#EF4444]' : 'bg-[#191917] border border-[#282824] text-white')">
        <div class="flex items-center gap-2.5 flex-wrap">
          <span class="w-2 h-2 rounded-full" :class="drillPhase === 'listen' ? 'bg-[#D5FF40]' : (drillPhase === 'sing' ? 'bg-[#EF4444]' : 'bg-[#10B981]')"></span>
          <span v-if="drillPhase === 'listen'">Fase 1: Dengarkan acuan nada (ikuti blok hijau menyala pada Piano Roll)</span>
          <span v-else-if="drillPhase === 'sing'">Fase 2: Giliran Anda bernyanyi. Ikuti blok nada target saat garis merah melintas.</span>
          <span v-else-if="drillPhase === 'summary'">Latihan selesai, skor {{ drillScore }}% ({{ drillScore >= 90 ? 'Grade A' : (drillScore >= 80 ? 'Grade B' : 'Grade C') }}). Rekomendasi: Lanjut ke modul berikutnya.</span>
          <span
            v-if="currentActiveGuideBlock && (drillPhase === 'listen' || drillPhase === 'sing')"
            class="px-2.5 py-0.5 rounded-[4px] bg-[#0E0E0D] border border-[#D5FF40]/60 text-[#D5FF40] font-semibold text-[11px]"
          >
            Target: {{ currentActiveGuideBlock.name }} ({{ currentActiveGuideBlock.solfege }})
          </span>
        </div>
        <div class="flex items-center gap-2">
          <button v-if="drillPhase === 'summary'" type="button" @click="startDrill(activeDrill)" class="px-2.5 py-1 rounded-[4px] bg-[#D5FF40] text-[#191917] text-[11px] font-bold cursor-pointer">
            Ulangi
          </button>
          <button v-if="drillPhase === 'summary'" type="button" @click="openSolfeggioCatalog" class="px-2.5 py-1 rounded-[4px] bg-[#141413] border border-[#282824] text-white text-[11px] cursor-pointer">
            Lanjut Latihan
          </button>
          <button type="button" @click="exitActiveDrill" class="px-2.5 py-1 rounded-[4px] bg-[#141413] border border-[#282824] hover:border-[#EF4444]/60 text-[#A1A1AA] hover:text-white text-[11px] cursor-pointer">
            Tutup Panduan
          </button>
        </div>
      </div>

      <!-- ======================================================== -->
      <!-- 3. GRID STUDIO: LEFT RUNWAY FLEXES, RIGHT PANEL COMPACT  -->
      <!-- ======================================================== -->
      <div v-if="studioMode === 'daw'" class="flex-1 min-h-0 w-full mt-2.5 flex flex-col lg:flex-row gap-2.5 items-stretch overflow-visible lg:overflow-hidden">
        <!-- LEFT DAW VIEWPORT (Flex-1 Expands to Fill Workspace) -->
        <div class="flex-1 min-h-0 w-full bg-[#141413] border border-[#282824] rounded-[8px] flex flex-col overflow-hidden shadow-sm lg:h-full">
          <!-- Track 01 Channel Strip (h-[38px] in FigCraft) -->
          <div class="min-h-[38px] py-1.5 sm:py-0 sm:h-[38px] bg-[#191917] border-b border-[#282824] px-2.5 sm:px-3.5 flex flex-wrap sm:flex-nowrap items-center justify-between gap-2 shrink-0 text-xs">
            <div class="flex items-center gap-2 min-w-0">
              <span class="w-[3px] h-[18px] rounded-full bg-[#D5FF40] shrink-0"></span>
              <span class="material-symbols-rounded text-[#D5FF40] text-[16px] shrink-0">mic</span>
              <span class="font-bold text-white text-xs whitespace-nowrap shrink-0">Trek Vokal Utama</span>
              <span class="hidden md:block w-[1px] h-3 bg-[#282824] shrink-0"></span>
              <span class="hidden md:inline text-[#A1A1AA] text-[11px] truncate max-w-[260px]">{{ cleanMicDeviceLabel }}</span>
            </div>

            <!-- Track Controls: M, S, Arm, Vol, Pan (All Poppins) -->
            <div class="flex flex-wrap sm:flex-nowrap items-center gap-1.5 sm:gap-2 shrink-0">
              <button
                type="button"
                class="w-5 h-5 rounded-[3px] border text-[9px] font-bold cursor-pointer transition-colors"
                :class="isMuted ? 'bg-[#EF4444] border-[#EF4444] text-white' : 'bg-[#0A0A09] border-[#282824] text-[#A1A1AA] hover:text-white'"
                @click="isMuted = !isMuted"
              >
                M
              </button>
              <button
                type="button"
                class="w-5 h-5 rounded-[3px] border text-[9px] font-bold cursor-pointer transition-colors"
                :class="isSolo ? 'bg-[#D5FF40] border-[#D5FF40] text-[#0A0A09]' : 'bg-[#0A0A09] border-[#282824] text-[#A1A1AA] hover:text-white'"
                @click="isSolo = !isSolo"
              >
                S
              </button>
              <button
                type="button"
                class="w-5 h-5 rounded-[3px] bg-[#240A0A] border border-[#4D1414] text-[#EF4444] flex items-center justify-center cursor-pointer"
                title="Arm Recording"
              >
                <span class="w-1.5 h-1.5 rounded-full bg-[#EF4444]"></span>
              </button>

              <div class="flex items-center gap-1.5 ml-1 sm:ml-2 whitespace-nowrap">
                <span class="text-[10px] text-[#A1A1AA] font-medium">Vol</span>
                <div class="w-14 sm:w-16 h-1 bg-[#0A0A09] rounded-full overflow-hidden border border-[#282824]">
                  <div class="h-full bg-[#D5FF40] w-3/4"></div>
                </div>
                <span class="text-[10px] text-[#D4D4D8] font-medium">-1.5 dB</span>
              </div>

              <span class="text-[10px] text-[#A1A1AA] font-medium ml-1 sm:ml-2 whitespace-nowrap">Pan: <strong class="text-[#D5FF40]">C</strong></span>
            </div>
          </div>

          <!-- Timeline Measure Ruler (h-[26px] in FigCraft) -->
          <div
            ref="rulerScrollRef"
            class="h-[26px] bg-[#141413] border-b border-[#282824] flex text-[10px] font-semibold text-[#A1A1AA] pl-16 shrink-0 items-center overflow-x-hidden overflow-y-hidden"
          >
            <div
              class="flex h-full items-center"
              :style="{ width: `${totalRunwayWidthPx}px`, minWidth: '100%' }"
            >
              <div
                v-for="bar in totalBarsCount"
                :key="'ruler-bar-' + bar"
                :style="{ width: `${barWidthPx}px` }"
                class="shrink-0 h-full px-2 border-r border-[#282824]/40 flex items-center justify-between"
              >
                <span>{{ bar }}.1</span>
                <span class="text-[8.5px] text-[#52525B]">{{ bar }}.3</span>
              </div>
            </div>
          </div>

          <!-- Chromatic Piano Roll Runway (Fills Remaining Height Proportionally) -->
          <div class="flex-1 min-h-0 flex items-stretch relative overflow-hidden bg-[#0A0A09]">
            <!-- Piano Keys (Width: 64px) -->
            <div class="w-16 bg-[#0E0E0D] border-r border-[#282824] flex flex-col shrink-0 text-[10px] font-semibold select-none z-20 lg:h-full">
              <div
                v-for="note in pianoKeys"
                :key="note.id"
                class="h-[18px] lg:h-auto lg:flex-1 lg:min-h-[12px] flex items-center justify-between px-2.5 border-b border-[#282824]/40 transition-colors shrink-0 lg:shrink"
                :class="[
                  note.isBlack ? 'bg-[#0E0E0D] text-[#A1A1AA]' : 'bg-[#141413] text-[#D4D4D8]',
                  currentNote === note.name && currentFreq > 0 ? '!bg-[#1A2204] !text-[#D5FF40] font-bold shadow-[inset_2px_0_0_#D5FF40]' : ''
                ]"
              >
                <span class="text-[9.5px] leading-none font-semibold" :class="note.name.startsWith('C') ? 'text-white font-bold' : ''">{{ note.name }}</span>
              </div>
            </div>

            <!-- Runway Grid Area (Flex-1) -->
            <div
              ref="pianoRollScrollRef"
              @scroll="syncRulerScroll"
              class="flex-1 flex flex-col relative lg:h-full overflow-x-auto overflow-y-hidden"
            >
              <div
                class="flex-1 lg:h-full relative flex flex-col"
                :style="{ width: `${totalRunwayWidthPx}px`, minWidth: '100%' }"
              >
                <!-- Grid Lines Flexing Proportionally -->
                <div
                  v-for="note in pianoKeys"
                  :key="'grid-' + note.id"
                  class="h-[18px] lg:h-auto lg:flex-1 lg:min-h-[12px] border-b border-[#282824]/30 relative shrink-0 lg:shrink"
                ></div>

                <!-- Vertical Bar Measure Dividers -->
                <div class="absolute inset-0 flex pointer-events-none">
                  <div
                    v-for="b in totalBarsCount"
                    :key="'col-' + b"
                    :style="{ width: `${barWidthPx}px` }"
                    class="h-full border-r border-[#282824]/40 shrink-0"
                  ></div>
                </div>

                <!-- Red Playhead Line -->
                <div
                  class="absolute top-0 bottom-0 w-0.5 bg-[#EF4444] z-20 pointer-events-none"
                  :style="{ left: `${playheadPosPx}px` }"
                >
                  <div class="w-1.5 h-1.5 rounded-full bg-[#EF4444] -translate-x-[2px] -translate-y-0.5"></div>
                </div>

                <!-- Center Standby Notice, Target Drill Guide Blocks, or Sung Blocks -->
                <div class="absolute inset-0 z-10 pointer-events-none overflow-hidden">
                  <!-- Target Solfeggio Visual Guide Blocks (Rendered on Piano Roll during Practice Mode) -->
                  <div
                    v-for="guide in drillGuideBlocks"
                    :key="'guide-' + guide.index"
                    class="absolute rounded-[4px] text-[10px] font-bold flex items-center justify-between px-2 whitespace-nowrap overflow-hidden transition-[width,left,transform,background-color,border-color] duration-150"
                    :class="currentActiveGuideBlock && currentActiveGuideBlock.index === guide.index
                      ?'bg-[#D5FF40]/40 border-2 border-[#D5FF40] text-white z-10'
                      : 'bg-[#D5FF40]/14 border border-dashed border-[#D5FF40]/65 text-[#D5FF40] z-[5]'"
                    :style="{
                      left: `${(guide.startTime / 3.0) * barWidthPx}px`,
                      top: `calc(${getMidiKeyIndex(guide.midiNote) * (100 / pianoKeys.length)}% + 1px)`,
                      height: `calc(${100 / pianoKeys.length}% - 2px)`,
                      width: `${Math.max(28, (guide.duration / 3.0) * barWidthPx)}px`
                    }"
                  >
                    <span class="font-bold truncate">{{ guide.name }}</span>
                    <span class="text-[9px] ml-1 opacity-90 shrink-0">{{ guide.solfege }}</span>
                  </div>

                  <!-- Standby Center Notice (Hidden when Solfeggio Drill Visual Guide is active) -->
                  <div
                    v-if="!isRecording && detectedNotesList.length === 0 && drillGuideBlocks.length === 0"
                    class="sticky left-0 w-full h-full flex flex-col items-center justify-center text-center p-6"
                  >
                    <div class="text-sm font-semibold text-white mb-1">
                      Studio Siap Merekam
                    </div>
                    <p class="text-xs text-[#A1A1AA] max-w-sm leading-relaxed font-medium">
                      Tekan tombol <strong class="text-[#EF4444]">Rekam</strong> di atas untuk mulai bernyanyi.
                    </p>
                  </div>

                  <!-- Active Pitch Blocks (Exact Proportional Width, Smooth Sustain & Zero Overlap) -->
                  <div
                    v-for="block in renderedPitchBlocks"
                    :key="block.renderKey"
                    class="absolute rounded-[3px] bg-[#D5FF40] text-[#0A0A09] text-[9.5px] font-bold flex items-center justify-between shadow-sm shadow-[#D5FF40]/30 border border-[#b8e61e] whitespace-nowrap z-10 px-1.5 overflow-hidden transition-[width] duration-75"
                    :style="{
                      left: `${block.leftPx}px`,
                      top: `calc(${getMidiKeyIndex(block.midiNote) * (100 / pianoKeys.length)}% + 1px)`,
                      height: `calc(${100 / pianoKeys.length}% - 2px)`,
                      width: `${block.widthPx}px`
                    }"
                    :title="`${block.note} (${block.cents >= 0 ? '+' : ''}${block.cents}c) • ${block.startTime.toFixed(2)}s (${block.duration.toFixed(2)}s)`"
                  >
                    <span v-if="block.widthPx >= 24" class="font-bold truncate text-[10px]">{{ block.note }}</span>
                    <span v-if="block.widthPx >= 54" class="text-[8.5px] ml-1.5 opacity-80 shrink-0 font-medium">{{ block.cents >= 0 ? '+' : '' }}{{ block.cents }}c</span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Waveform Dynamics Lane (Pinned h-[80px] in FigCraft) -->
          <div class="h-[80px] bg-[#191917] border-t border-[#282824] flex items-center shrink-0 overflow-hidden relative">
            <div class="w-16 h-full border-r border-[#282824] flex flex-col items-center justify-center text-[9px] font-semibold leading-tight shrink-0 bg-[#0E0E0D]">
              <span class="text-[#A1A1AA]">Audio</span>
              <span class="text-[#A1A1AA]">PCM dB</span>
            </div>
            <div class="flex-1 px-4 flex items-center justify-between gap-1">
              <span
                v-for="(val, i) in pcmLevels"
                :key="i"
                class="w-1 rounded-full transition-[width,left,transform,background-color,border-color] duration-75"
                :style="{
                  height: `${Math.max(4, val * 52)}px`,
                  backgroundColor: val > 0.6 ? '#D5FF40' : (val > 0.25 ? '#A1A1AA' : '#282824')
                }"
              ></span>
            </div>
          </div>
        </div>

        <!-- ======================================================== -->
        <!-- RIGHT VOCAL INSPECTOR PANEL (EXACT FIGCRAFT 1:1, NO FLEX) -->
        <!-- Chassis #141413, Border #282824, Padding 15px            -->
        <!-- Fixed exact card heights matching FigCraft tokens         -->
        <!-- ======================================================== -->
        <div class="w-full lg:w-[418px] bg-[#141413] border border-[#282824] rounded-[8px] p-[15px] shrink-0 flex flex-col gap-2.5 shadow-sm overflow-y-auto">
          <!-- 0. TABS ROW (388x33, bg #191917, rounded 6px) -->
          <div class="min-h-[34px] bg-[#191917] border border-[#282824] rounded-[6px] p-1 flex items-center gap-1 text-[11px] sm:text-xs font-medium shrink-0">
            <button
              type="button"
              class="flex-1 py-1 px-1.5 rounded-[4px] text-center whitespace-nowrap cursor-pointer transition-colors"
              :class="inspectorTab === 'pitch' ? 'bg-[#242422] text-[#D5FF40] font-semibold shadow-sm' : 'text-[#A1A1AA] hover:text-white'"
              @click="inspectorTab = 'pitch'"
            >
              <span class="sm:hidden">Intonasi</span>
              <span class="hidden sm:inline">Intonasi dan Nada</span>
            </button>
            <button
              type="button"
              class="flex-1 py-1 px-1.5 rounded-[4px] text-center whitespace-nowrap cursor-pointer transition-colors"
              :class="inspectorTab === 'fx' ? 'bg-[#242422] text-[#D5FF40] font-semibold shadow-sm' : 'text-[#A1A1AA] hover:text-white'"
              @click="inspectorTab = 'fx'"
            >
              <span class="sm:hidden">Efek &amp; Mic</span>
              <span class="hidden sm:inline">Efek dan Mikrofon</span>
            </button>
            <button
              type="button"
              class="flex-1 py-1 px-1.5 rounded-[4px] text-center whitespace-nowrap cursor-pointer transition-colors"
              :class="inspectorTab === 'report' ? 'bg-[#242422] text-[#D5FF40] font-semibold shadow-sm' : 'text-[#A1A1AA] hover:text-white'"
              @click="inspectorTab = 'report'"
            >
              Rapor Sesi
            </button>
          </div>

          <!-- TAB 1: INTONASI & PITCH (Exact FigCraft Heights) -->
          <template v-if="inspectorTab === 'pitch'">
            <!-- Performance HUD Live Notice during Recording -->
            <div
              v-if="isRecording"
              class="flex items-center justify-between px-3 py-1.5 rounded-[6px] bg-[#1A2204] border border-[#3E520A] text-[#D5FF40] text-xs font-medium shrink-0 animate-fade-in"
            >
              <div class="flex items-center gap-2">
                <span class="w-2 h-2 rounded-full bg-[#D5FF40]"></span>
                <span class="font-semibold text-white">Tampilan Performa Langsung</span>
                <span class="text-[#A1A1AA] hidden sm:inline">(Fokus Pitch)</span>
              </div>
              <button
                type="button"
                class="text-[11px] text-[#D5FF40] hover:underline cursor-pointer font-medium"
                @click="isPerformanceHudActive = !isPerformanceHudActive"
              >
                {{ isPerformanceHudActive ? 'Tampilkan Semua [H]' : 'Mode Fokus HUD [H]' }}
              </button>
            </div>

            <!-- 1. PITCH READOUT CARD (388x221, bg #191917, border #282824) -->
            <div
              role="status"
              aria-live="polite"
              aria-atomic="true"
              class="h-[221px] bg-[#191917] border border-[#282824] rounded-[8px] p-3.5 flex flex-col justify-between shrink-0 shadow-sm"
            >
              <div class="flex items-center justify-between">
                <span class="text-xs font-medium text-[#A1A1AA]">Nada Terdeteksi Real-time</span>
                <span
                  class="text-[11px] font-semibold flex items-center gap-1.5"
                  :class="currentFreq > 0 && Math.abs(currentCents) <= 10 ? 'text-[#D5FF40]' : 'text-[#A1A1AA]'"
                >
                  <span class="w-1.5 h-1.5 rounded-full" :class="currentFreq > 0 ? 'bg-[#D5FF40]' : 'bg-[#A1A1AA]'"></span>
                  <template v-if="currentFreq > 0">
                    <span class="font-mono tabular-nums">{{ currentCents >= 0 ? '+' : '' }}{{ currentCents }}</span>
                    <span>sen (In-Tune)</span>
                  </template>
                  <span v-else>Siaga</span>
                </span>
              </div>

              <!-- Big Note & Hz (Poppins Bold) -->
              <div class="flex items-baseline justify-between py-0.5">
                <div class="text-4xl sm:text-5xl font-black text-white tracking-tight">
                  {{ currentFreq > 0 ? currentNote : '--' }}
                </div>
                <div class="text-xs font-semibold text-[#A1A1AA] tabular-nums">
                  {{ currentFreq > 0 ? `${currentFreq.toFixed(1)} Hz` : '0.0 Hz' }}
                </div>
              </div>

              <!-- Cent Deviation Slider (-50c Flat ... 0c In-Tune ... +50c Sharp) -->
              <div class="space-y-1">
                <div class="flex justify-between text-[11px] font-medium text-[#A1A1AA]">
                  <span>-50c Flat</span>
                  <span class="text-[#D5FF40] font-semibold">0c In-Tune</span>
                  <span>+50c Sharp</span>
                </div>
                <div class="h-2.5 bg-[#0A0A09] rounded-full border border-[#282824] relative overflow-hidden flex items-center justify-center">
                  <!-- Center sweet spot (36x10) -->
                  <div class="w-9 h-full bg-[#1A2204] border-x border-[#3E520A]"></div>
                  <!-- Moving needle indicator -->
                  <div
                    class="absolute top-0.5 bottom-0.5 w-1 rounded-full transition-[width,left,transform,background-color,border-color] duration-75"
                    :class="Math.abs(currentCents) <= 10 ?'bg-[#D5FF40]':'bg-[#EF4444]'"
                    :style="{
                      left: `${Math.max(2, Math.min(98, 50 + (currentCents / 50) * 48))}%`,
                      transform: 'translateX(-50%)'
                    }"
                  ></div>
                </div>
              </div>

              <!-- Register Suara (Formant AI) -->
              <div class="space-y-1 pt-0.5">
                <div class="flex justify-between text-[11px] font-medium text-[#A1A1AA]">
                  <span>Register Suara (Formant AI)</span>
                  <span :class="activeVocalRegister !== 'Siaga' ? 'text-[#D5FF40] font-semibold' : 'text-[#A1A1AA]'">
                    {{ activeVocalRegister }}
                  </span>
                </div>
                <div class="h-6 bg-[#141413] border border-[#282824] rounded-[4px] p-0.5 grid grid-cols-3 gap-1">
                  <button
                    v-for="reg in ['Chest Voice', 'Mixed Voice', 'Head Voice']"
                    :key="reg"
                    type="button"
                    class="py-0.5 rounded-[3px] text-[11px] font-medium text-center transition-colors cursor-default"
                    :class="activeVocalRegister === reg
                      ? 'bg-[#1A2204] text-[#D5FF40] font-semibold'
                      : 'text-[#A1A1AA]'"
                  >
                    {{ reg }}
                  </button>
                </div>
              </div>
            </div>

            <!-- 2. CALIBRATED PITCH-CENTS & VIBRATO OSCILLOSCOPE CARD -->
            <div
              class="bg-[#191917] border border-[#282824] rounded-[8px] p-2.5 flex flex-col gap-2 shrink-0 shadow-sm transition-opacity duration-300"
              :class="isRecording && isPerformanceHudActive ? 'opacity-35 hover:opacity-100' : 'opacity-100'"
            >
              <div class="flex items-center justify-between text-xs gap-2">
                <span class="font-medium text-[#A1A1AA] truncate">Stabilitas Vokal dan Vibrato</span>
                <span
                  class="inline-flex items-center gap-1.5 text-[11px] font-medium shrink-0"
                  :class="stabilityBadgeClass"
                >
                  <span class="w-1.5 h-1.5 rounded-full" :class="stabilityDotClass"></span>
                  <span>{{ stabilityStatusLabel }}</span>
                </span>
              </div>

              <div class="h-[64px] bg-[#0A0A09] rounded-[6px] border border-[#282824] overflow-hidden relative">
                <canvas ref="vibratoCanvasRef" class="w-full h-full block"></canvas>
              </div>

              <div class="grid grid-cols-1 sm:grid-cols-3 gap-1.5">
                <div class="bg-[#141413] border border-[#282824] rounded-[5px] px-2.5 sm:px-2 py-2 sm:py-1.5 min-w-0 flex sm:block items-center justify-between gap-2">
                  <div class="min-w-0">
                    <div class="text-[11px] font-semibold text-[#A1A1AA]">Stabilitas Nada</div>
                    <div class="text-[10.5px] sm:text-[11px] text-[#71717A] sm:text-[#A1A1AA] tabular-nums sm:hidden">
                      {{ jitterCents !== null ? `Jitter ±${jitterCents.toFixed(1)}c` : 'Deviasi Nada' }}
                    </div>
                  </div>
                  <div class="text-xs font-bold font-mono tabular-nums sm:mt-0.5 shrink-0" :class="stabilityScore !== null ? 'text-white' : 'text-[#A1A1AA]'">
                    {{ stabilityScore !== null ? `${stabilityScore}%` : '--' }}
                  </div>
                  <div class="hidden sm:block text-[11px] text-[#A1A1AA] tabular-nums truncate">
                    {{ jitterCents !== null ? `Jitter ±${jitterCents.toFixed(1)}c` : 'Deviasi Nada' }}
                  </div>
                </div>

                <div class="bg-[#141413] border border-[#282824] rounded-[5px] px-2.5 sm:px-2 py-2 sm:py-1.5 min-w-0 flex sm:block items-center justify-between gap-2">
                  <div class="min-w-0">
                    <div class="text-[11px] font-semibold text-[#A1A1AA]">Laju Vibrato</div>
                    <div class="text-[10.5px] sm:text-[11px] text-[#71717A] sm:text-[#A1A1AA] sm:hidden">
                      {{ vibratoRateHz !== null ? (vibratoRateHz >= 5.0 && vibratoRateHz <= 7.2 ? 'Ideal 5–7 Hz' : 'Modulasi Cepat') : 'Target 5.5–7 Hz' }}
                    </div>
                  </div>
                  <div class="text-xs font-bold tabular-nums sm:mt-0.5 shrink-0" :class="vibratoRateHz !== null ? 'text-[#D5FF40] font-mono' : 'text-[#A1A1AA]'">
                    {{ vibratoRateHz !== null ? `${vibratoRateHz.toFixed(1)} Hz` : (activePitchSamples > 12 ? 'Lurus' : '-- Hz') }}
                  </div>
                  <div class="hidden sm:block text-[11px] text-[#A1A1AA] truncate">
                    {{ vibratoRateHz !== null ? (vibratoRateHz >= 5.0 && vibratoRateHz <= 7.2 ? 'Ideal 5–7 Hz' : 'Modulasi Cepat') : 'Target 5.5–7 Hz' }}
                  </div>
                </div>

                <div class="bg-[#141413] border border-[#282824] rounded-[5px] px-2.5 sm:px-2 py-2 sm:py-1.5 min-w-0 flex sm:block items-center justify-between gap-2">
                  <div class="min-w-0">
                    <div class="text-[11px] font-semibold text-[#A1A1AA]">Ayunan Nada</div>
                    <div class="text-[10.5px] sm:text-[11px] text-[#71717A] sm:text-[#A1A1AA] sm:hidden">Lebar Ayunan</div>
                  </div>
                  <div class="text-xs font-bold font-mono tabular-nums sm:mt-0.5 shrink-0" :class="vibratoExtentCents !== null ? 'text-white' : 'text-[#A1A1AA]'">
                    {{ vibratoExtentCents !== null ? `±${Math.round(vibratoExtentCents)}c` : '--' }}
                  </div>
                  <div class="hidden sm:block text-[11px] text-[#A1A1AA] truncate">Lebar Ayunan</div>
                </div>
              </div>
            </div>

            <!-- 3. SESSION SCORE CARD (bg #191917, border #282824) -->
            <div
              class="min-h-[56px] bg-[#191917] border border-[#282824] rounded-[8px] px-3 py-2.5 flex flex-col justify-center shrink-0 shadow-sm transition-opacity duration-300"
              :class="isRecording && isPerformanceHudActive ? 'opacity-35 hover:opacity-100' : 'opacity-100'"
            >
              <div class="flex items-center justify-between gap-2">
                <div class="min-w-0">
                  <div class="text-[11px] text-[#A1A1AA] font-medium">Akurasi Frasa Sesi</div>
                  <div class="text-xs font-bold text-[#E4E4E7] mt-0.5">Jangkauan: {{ activeRangeObj.label }}</div>
                </div>
                <div class="text-right shrink-0">
                  <div class="text-xs font-bold text-[#D5FF40]">
                    {{ sessionScoreDisplay }}
                  </div>
                  <span class="text-[11px] text-[#A1A1AA] font-medium">Skor Sesi</span>
                </div>
              </div>
            </div>

            <!-- 4. VU CARD (388x56, bg #191917, border #282824) -->
            <div
              class="min-h-[56px] bg-[#191917] border border-[#282824] rounded-[8px] px-3 py-2.5 flex flex-col justify-between gap-2 shrink-0 shadow-sm transition-opacity duration-300"
              :class="isRecording && isPerformanceHudActive ? 'opacity-35 hover:opacity-100' : 'opacity-100'"
            >
              <div class="flex items-center justify-between text-[11px] font-medium">
                <span class="text-[#A1A1AA]">Input Level Sinyal</span>
                <span class="text-[#A1A1AA] flex items-center gap-1.5">
                  <span class="font-mono tabular-nums">{{ signalDbfs }} dBFS</span>
                  <span class="text-[#D4D4D8]">({{ signalPercent > 20 ? 'Optimal' : 'Hening' }})</span>
                </span>
              </div>
              <div class="h-1.5 bg-[#0A0A09] rounded-full border border-[#282824] overflow-hidden">
                <div
                  class="h-full bg-[#D5FF40] rounded-full transition-[width,left,transform,background-color,border-color] duration-75"
                  :style="{ width: `${signalPercent}%` }"
                ></div>
              </div>
            </div>

            <!-- Bottom Actions Row: Ulang & Evaluasi AI (Di Paling Bawah Tab Intonasi dan Nada) -->
            <div
              v-if="isReviewStage"
              class="flex items-center gap-2 mt-auto shrink-0"
            >
              <button
                type="button"
                @click="handleReRecord"
                class="h-9 px-3.5 rounded-[6px] bg-[#191917] hover:bg-[#20201E] border border-[#282824] hover:border-[#3E520A] text-[#D4D4D8] hover:text-white text-xs font-medium cursor-pointer transition-colors active:scale-95 flex items-center gap-1.5 shrink-0"
              >
                <span class="material-symbols-rounded text-[16px]">refresh</span>
                <span>Ulang</span>
              </button>
              <button
                type="button"
                @click="openConfirmationModal"
                class="flex-1 h-9 px-3.5 rounded-[6px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#0F0F0F] text-xs font-semibold flex items-center justify-center gap-1.5 transition-[background-color,border-color,color,transform] active:scale-95 cursor-pointer shadow-sm"
              >
                <span>Evaluasi</span>
                <span class="material-symbols-rounded text-[16px]">arrow_forward</span>
              </button>
            </div>
          </template>

          <!-- TAB 2: EFEK & MIC HARDWARE -->
          <template v-else-if="inspectorTab === 'fx'">
            <div class="bg-[#191917] border border-[#282824] rounded-[8px] p-3.5 space-y-3 text-xs">
              <div class="font-bold text-white text-xs">Perangkat Audio dan Pemantauan</div>
              <div class="space-y-1 text-[11px]">
                <div class="text-[#A1A1AA]">Input Microphone Real Device</div>
                <div v-if="audioInputDevices.length > 1" class="relative">
                  <select
                    :value="selectedAudioDeviceId"
                    @change="switchAudioInputDevice($event.target.value)"
                    class="w-full p-2 bg-[#0A0A09] border border-[#282824] hover:border-[#3E520A] rounded-[4px] text-white text-xs font-medium focus:outline-none focus:border-[#D5FF40] cursor-pointer appearance-none truncate"
                  >
                    <option v-for="dev in audioInputDevices" :key="dev.deviceId" :value="dev.deviceId">
                      {{ formatDeviceLabel(dev.label) || `Mikrofon ${dev.deviceId.slice(0, 8)}` }}
                    </option>
                  </select>
                </div>
                <div v-else class="p-2 bg-[#0A0A09] border border-[#282824] rounded-[4px] text-white font-medium flex items-center justify-between">
                  <span class="truncate text-xs">{{ cleanMicDeviceLabel }}</span>
                  <span class="text-[#10B981] text-[10px] font-bold shrink-0 ml-2">Terhubung</span>
                </div>
              </div>
              <div class="space-y-1 text-[11px]">
                <div class="text-[#A1A1AA]">Rentang Oktaf Piano Roll</div>
                <select
                  :value="selectedRangeId"
                  @change="applyRangeSelection($event.target.value)"
                  class="w-full p-2 bg-[#0A0A09] border border-[#282824] hover:border-[#3E520A] rounded-[4px] text-[#D5FF40] text-xs font-semibold focus:outline-none cursor-pointer"
                >
                  <option v-for="opt in RANGE_OPTIONS" :key="opt.id" :value="opt.id">
                    {{ opt.name }}
                  </option>
                </select>
              </div>
              <div class="space-y-1.5 text-[11px]">
                <div class="flex justify-between text-[#A1A1AA]">
                  <span>Sensitivitas Noise Gate</span>
                  <span class="text-[#D5FF40] font-semibold font-mono tabular-nums">{{ micNoiseGateDbfs }} dBFS</span>
                </div>
                <input
                  type="range"
                  min="-50"
                  max="-24"
                  step="2"
                  v-model.number="micNoiseGateDbfs"
                  class="w-full accent-[#D5FF40] cursor-pointer h-1.5 bg-[#0A0A09] rounded-lg border border-[#282824]"
                />
                <div class="flex justify-between text-[9px] text-[#A1A1AA]">
                  <span>-50 dB (Sensitif)</span>
                  <span>-40 dB (Standar)</span>
                  <span>-24 dB (Ketat)</span>
                </div>
              </div>
              <div class="space-y-1 text-[11px]">
                <div class="text-[#A1A1AA]">Status Pemrosesan Audio</div>
                <div class="p-2 bg-[#0A0A09] border border-[#282824] rounded-[4px] text-[#A1A1AA] text-[10px]">
                  Audio Real-time, Latensi Rendah
                </div>
              </div>

              <!-- Real-Time Clipping Guardrail Status -->
              <div class="pt-2 border-t border-[#282824] space-y-1.5">
                <div class="text-[#A1A1AA] text-[10px] font-bold">Protokol Keselamatan dan Pemrosesan Nada</div>
                <div class="p-2 bg-[#0A0A09] border border-[#282824] rounded-[4px] flex items-center justify-between text-[10px]">
                  <span class="text-[#A1A1AA]">Clipping Guardrail (0.0 dBFS)</span>
                  <span :class="clippingTrimApplied ? 'text-[#D5FF40] font-semibold' : 'text-[#10B981] font-semibold'">
                    {{ clippingTrimApplied ? 'Trim -6.0 dB Aktif' : 'Otomatis Aktif' }}
                  </span>
                </div>
              </div>
            </div>
          </template>

          <!-- TAB 3: RAPOR SESI RIWAYAT -->
          <template v-else-if="inspectorTab === 'report'">
            <div class="bg-[#191917] border border-[#282824] rounded-[8px] p-3.5 space-y-2.5 text-xs">
              <div class="flex items-center justify-between">
                <span class="font-bold text-white text-xs">Riwayat Sesi Tersimpan</span>
                <router-link to="/analytics" class="inline-flex items-center gap-0.5 text-[10px] text-[#38BDF8] hover:underline">
                  <span>Semua Rapor</span>
                  <span class="material-symbols-rounded text-[13px]">arrow_forward</span>
                </router-link>
              </div>
              <div v-if="savedReportsList.length === 0" class="text-[11px] text-[#A1A1AA] py-4 text-center">
                Belum ada rekaman sesi vokal yang tersimpan. Tekan 'Rekam' untuk memulai.
              </div>
              <div v-else class="space-y-1.5">
                <div
                  v-for="rep in savedReportsList.slice(0, 4)"
                  :key="rep.id"
                  class="p-2 bg-[#0A0A09] border border-[#282824] rounded-[4px] flex items-center justify-between text-[11px]"
                >
                  <div>
                    <div class="font-semibold text-white">{{ rep.song_title || 'Sesi Vokal' }}</div>
                    <div class="text-[9px] text-[#A1A1AA] flex items-center gap-2">
                      <span>{{ rep.notes_detected || 'C4-G4' }}</span>
                      <span class="font-mono tabular-nums">{{ rep.duration_seconds }}s</span>
                    </div>
                  </div>
                  <div class="text-right">
                    <div class="text-[#D5FF40] font-bold font-mono tabular-nums text-xs">{{ rep.overall_score }}%</div>
                    <router-link :to="`/report?id=${rep.id}`" class="inline-flex items-center gap-0.5 text-[9px] text-[#38BDF8] hover:underline">
                      <span>Rapor</span>
                      <span class="material-symbols-rounded text-[12px]">arrow_forward</span>
                    </router-link>
                  </div>
                </div>
              </div>
            </div>
          </template>
        </div>
      </div>

      <!-- ======================================================== -->
      <!-- 3B. SOLFEGGIO CATALOG (Fills Viewport, Zero Empty Space) -->
      <!-- ======================================================== -->
      <div v-else-if="studioMode === 'solfeggio'" class="flex-1 min-h-0 w-full flex flex-col justify-start gap-3 sm:gap-4 rounded-[8px] bg-[#141413] border border-[#282824] p-4 sm:py-4 sm:px-6 lg:px-8 shadow-sm overflow-visible lg:overflow-hidden">
        <!-- C_Hdr -->
        <div class="min-h-[46px] flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-2 border-b border-[#282824]/60 shrink-0">
          <div>
            <h2 class="text-base sm:text-[18px] font-bold text-white tracking-tight">Katalog Latihan Solfeggio</h2>
            <p class="text-xs text-[#8E8E93] mt-0.5">Pilih modul latihan intonasi dan pendengaran auditori metode Listen-then-Sing.</p>
          </div>
          <!-- Filter Pills -->
          <div class="flex flex-wrap items-center gap-1.5 text-xs font-semibold self-start sm:self-auto">
            <button
              type="button"
              @click="selectedFilter = 'Semua'"
              class="px-2.5 py-1 rounded-[5px] border cursor-pointer transition-colors"
              :class="selectedFilter === 'Semua' ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]' : 'bg-transparent border-transparent text-[#A1A1AA] hover:text-white'"
            >
              Semua Modul (6)
            </button>
            <button
              type="button"
              @click="selectedFilter = 'Pemula'"
              class="px-2.5 py-1 rounded-[5px] border cursor-pointer transition-colors"
              :class="selectedFilter === 'Pemula' ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]' : 'bg-transparent border-transparent text-[#A1A1AA] hover:text-white'"
            >
              Pemula
            </button>
            <button
              type="button"
              @click="selectedFilter = 'Menengah'"
              class="px-2.5 py-1 rounded-[5px] border cursor-pointer transition-colors"
              :class="selectedFilter === 'Menengah' ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]' : 'bg-transparent border-transparent text-[#A1A1AA] hover:text-white'"
            >
              Menengah
            </button>
            <button
              type="button"
              @click="selectedFilter = 'Mahir'"
              class="px-2.5 py-1 rounded-[5px] border cursor-pointer transition-colors"
              :class="selectedFilter === 'Mahir' ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]' : 'bg-transparent border-transparent text-[#A1A1AA] hover:text-white'"
            >
              Mahir
            </button>
          </div>
        </div>

        <!-- Cards_Grid: Fills Viewport Completely (2 equal rows, 14px gap, zero void) -->
        <div
          class="flex-1 min-h-0 w-full grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-[14px] overflow-y-auto pr-0.5"
          :class="filteredDrills.length > 3 ? 'lg:grid-rows-2' : 'lg:grid-rows-1'"
        >
          <div
            v-for="drill in filteredDrills"
            :key="drill.id"
            class="h-full min-h-[220px] rounded-[8px] bg-[#191917] border border-[#282824] p-4 sm:p-5 flex flex-col justify-between transition-[width,left,transform,background-color,border-color] duration-200 cursor-pointer group shadow-sm hover:border-[#D5FF40]"
            @click="selectedDrill = drill"
          >
            <!-- Top Meta -->
            <div>
              <div class="h-4 flex items-center justify-between text-xs mb-1.5">
                <span class="font-semibold text-[11px] text-[#8E8E93] group-hover:text-[#D5FF40] transition-colors">
                  Tingkat: {{ drill.level }}
                </span>
                <span class="text-[#A1A1AA] text-[10px]">{{ drill.duration }}, 3 Fase</span>
              </div>
              <h3 class="text-[15px] sm:text-base font-semibold text-white group-hover:text-[#D5FF40] transition-colors leading-snug">
                {{ drill.title }}
              </h3>
              <div class="text-[11.5px] sm:text-xs font-medium text-white/90 mt-1">{{ drill.formula }}</div>
              <p class="text-[11px] text-[#A1A1AA] mt-2 leading-relaxed line-clamp-3 sm:line-clamp-4">{{ drill.desc }}</p>
            </div>

            <!-- Spacer -->
            <div class="flex-1 min-h-[12px]"></div>

            <!-- Bottom Row -->
            <div class="h-[18px] flex items-center justify-between text-xs pt-1 border-t border-[#282824]/40">
              <span class="text-[10px] sm:text-[11px] text-[#A1A1AA]">{{ drill.spec }}</span>
              <span class="font-semibold text-[11px] sm:text-xs text-[#A1A1AA] group-hover:text-[#D5FF40] flex items-center gap-1 group-hover:translate-x-0.5 transition-[width,left,transform,background-color,border-color]">
                <span>Buka Latihan</span>
                <span class="material-symbols-rounded text-[15px]">arrow_forward</span>
              </span>
            </div>
          </div>
        </div>
      </div>



      <!-- ======================================================== -->
      <!-- 4. STUDIO BOTTOM STATUS BAR (FigCraft Exact 1:1, Poppins) -->
      <!-- ======================================================== -->
      <footer class="h-5 flex items-center justify-between px-1 text-[10px] font-medium text-[#A1A1AA] shrink-0 mt-auto">
        <div class="flex items-center gap-2">
          <span class="w-1.5 h-1.5 rounded-full" :class="savedReportId ? 'bg-[#10B981]' : (pendingTakePayload ? 'bg-[#F59E0B]' : 'bg-[#D5FF40]')"></span>
          <span>{{ savedReportId ? `Sesi Tersimpan di Cloud (ID: #${savedReportId})` : (isLoggedIn ? 'Tersimpan di Cloud' : 'Mode Tamu (Belum Tersimpan)') }}</span>
          <router-link
            v-if="savedReportId"
            :to="`/report?session_id=${savedReportId}`"
            class="text-[#38BDF8] hover:underline ml-1"
          >
            [Buka Rapor AI]
          </router-link>
          <button
            v-else-if="!isLoggedIn && pendingTakePayload"
            type="button"
            @click="showLoginToSaveModal = true"
            class="text-[#D5FF40] hover:underline ml-1 font-semibold cursor-pointer"
          >
            [Masuk untuk Simpan]
          </button>
        </div>
        <div class="hidden sm:flex items-center gap-2 text-[#52525B]">
          <span>Audio Real-time</span>
          <span class="w-[1px] h-2.5 bg-[#282824]"></span>
          <span class="font-mono tabular-nums">{{ activeSampleRateKhz }} kHz</span>
          <span class="w-[1px] h-2.5 bg-[#282824]"></span>
          <span>Latensi Rendah</span>
        </div>
      </footer>
    </div>

    <!-- ======================================================== -->
    <!-- 5. UNIFIED STUDIO NAVIGATION DRAWER                      -->
    <!-- ======================================================== -->
    <StudioBurgerDrawer
      :open="isNavOpen"
      :page-title="activeDrill?.title || currentSessionLabel"
      page-subtitle="Audio dan data pitch tersimpan otomatis di cloud."
      :status-badge="isRecording ? 'Merekam Live' : 'Auto-Save Aktif'"
      :has-local-catalog="true"
      @close="isNavOpen = false"
      @open-solfeggio="openSolfeggioCatalog"
    />

    <!-- ======================================================== -->
    <!-- 6. FLOATING DRILL DETAIL MODAL (Screen_08 FigCraft 1:1)  -->
    <!-- ======================================================== -->
    <DrillDetailModal
      :model-value="!!selectedDrill"
      :drill="selectedDrill"
      :system-config="catalogSystemConfig"
      :user-summary="catalogUserSummary"
      @update:model-value="val => { if (!val) selectedDrill = null; }"
      @start-drill="startDrill"
    />

    <!-- ======================================================== -->
    <!-- 7. MODAL: MIC PERMISSION DENIED (Page 09 ID 70189)       -->
    <!-- ======================================================== -->
    <div
      v-if="showMicPermissionModal"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm"
      @click.self="showMicPermissionModal = false"
    >
      <div class="w-full max-w-[640px] bg-[#141413] border border-[#282824] rounded-[12px] p-6 shadow-2xl flex flex-col gap-4 text-xs font-sans max-h-[90vh] overflow-y-auto">
        <div class="flex items-center justify-between pb-3 border-b border-[#282824]">
          <div class="flex items-center gap-2 text-[#EF4444]">
            <span class="material-symbols-rounded text-[#EF4444] text-[20px]">error</span>
            <h3 class="text-sm font-bold text-white">Peringatan Sistem: Akses Mikrofon Ditolak Oleh Peramban / OS</h3>
          </div>
          <button type="button" @click="showMicPermissionModal = false" class="text-[#A1A1AA] hover:text-white cursor-pointer flex items-center justify-center" aria-label="Tutup">
            <span class="material-symbols-rounded text-[18px]">close</span>
          </button>
        </div>

        <p class="text-xs text-[#8E8E93] leading-relaxed">
          Peramban belum mengizinkan akses ke mikrofon Anda.
        </p>

        <div class="p-3 bg-[#0F0F0F] border border-[#282824] rounded-[6px] space-y-1">
          <div class="text-[10px] font-bold text-[#EF4444]">
            Tidak Ada Sinyal Audio
          </div>
          <p class="text-[11px] text-[#A1A1AA]">
            Sistem memerlukan izin mikrofon untuk mendeteksi nada suara Anda secara langsung.
          </p>
        </div>

        <!-- 3 Steps Unblock Guide -->
        <div class="space-y-2">
          <div class="text-[11px] font-bold text-white">
            Panduan Mengaktifkan Mikrofon:
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-2 text-[11px]">
            <div class="p-3 bg-[#191917] border border-[#282824] rounded-[6px] space-y-1">
              <span class="text-[10px] font-bold text-[#D5FF40] block">Langkah 1</span>
              <strong class="text-white block text-xs">Buka Ikon Gembok</strong>
              <p class="text-[10px] text-[#A1A1AA] leading-snug">Klik ikon gembok atau setelan izin di sebelah kiri alamat peramban.</p>
            </div>
            <div class="p-3 bg-[#191917] border border-[#282824] rounded-[6px] space-y-1">
              <span class="text-[10px] font-bold text-[#D5FF40] block">Langkah 2</span>
              <strong class="text-white block text-xs">Izinkan Mikrofon</strong>
              <p class="text-[10px] text-[#A1A1AA] leading-snug">Ubah opsi 'Mikrofon' dari blokir menjadi izinkan.</p>
            </div>
            <div class="p-3 bg-[#191917] border border-[#282824] rounded-[6px] space-y-1">
              <span class="text-[10px] font-bold text-[#D5FF40] block">Langkah 3</span>
              <strong class="text-white block text-xs">Muat Ulang Halaman</strong>
              <p class="text-[10px] text-[#A1A1AA] leading-snug">Klik tombol coba lagi di bawah atau muat ulang halaman.</p>
            </div>
          </div>
        </div>

        <div class="pt-3 border-t border-[#282824] flex items-center justify-between gap-3">
          <button
            type="button"
            @click="retryMicConnection(); showMicPermissionModal = false"
            class="h-10 px-5 rounded-[6px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] font-bold text-xs cursor-pointer"
          >
            Coba Deteksi Ulang Mikrofon
          </button>
          <button
            type="button"
            @click="showMicPermissionModal = false"
            class="h-10 px-4 rounded-[6px] bg-[#191917] hover:bg-[#242422] border border-[#282824] text-white text-xs cursor-pointer"
          >
            Tutup
          </button>
        </div>
      </div>
    </div>

    <!-- ======================================================== -->
    <!-- 8. MODAL: DSP CLIPPING & LATENCY ALERT (Page 09 ID 70245)-->
    <!-- ======================================================== -->
    <div
      v-if="showClippingModal"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm"
      @click.self="showClippingModal = false"
    >
      <div class="w-full max-w-[720px] bg-[#141413] border border-[#282824] rounded-[12px] p-6 shadow-2xl flex flex-col gap-4 text-xs font-sans max-h-[90vh] overflow-y-auto">
        <div class="flex items-center justify-between pb-3 border-b border-[#282824]">
          <div class="flex items-center gap-2 text-[#EF4444]">
            <span class="material-symbols-rounded text-[#EF4444] text-[20px]">warning</span>
            <h3 class="text-sm font-bold text-white">Peringatan Audio: Sinyal Terlalu Keras dan Buffer Jitter Detected</h3>
          </div>
          <button type="button" @click="showClippingModal = false" class="text-[#A1A1AA] hover:text-white cursor-pointer flex items-center justify-center" aria-label="Tutup">
            <span class="material-symbols-rounded text-[18px]">close</span>
          </button>
        </div>

        <p class="text-xs text-[#8E8E93] leading-relaxed">
          Perekaman take dihentikan sementara untuk mencegah anomali kalkulasi pitch dan distorsi harmonik pada sinyal vokal.
        </p>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <!-- Card 1: Clipping -->
          <div class="p-4 bg-[#191917] border border-[#EF4444]/40 rounded-[8px] space-y-2">
            <div class="flex items-center justify-between">
              <span class="text-[11px] font-bold text-[#EF4444]">
                Sinyal Terlalu Keras (<span class="font-mono tabular-nums">{{ clipPeakDbfs >= 0 ? `+${clipPeakDbfs.toFixed(1)}` : clipPeakDbfs.toFixed(1) }} dBFS</span>)
              </span>
              <span class="text-[9px] text-[#A1A1AA]">Batas: <span class="font-mono tabular-nums">0.0 dBFS</span></span>
            </div>
            <div class="text-[11px] text-white">
              Kondisi: <strong>Terjadi Pemotongan Sinyal (<span class="font-mono tabular-nums">{{ clippingEventsCount }}</span> puncak)</strong>
            </div>
            <p class="text-[10px] text-[#A1A1AA] leading-relaxed">
              Suara vokal terlalu dekat atau terlalu kencang. Mundurkan mikrofon sedikit atau aktifkan peredaman di bawah.
            </p>
            <button
              type="button"
              @click="clippingTrimApplied = true"
              class="w-full h-8 rounded-[4px] bg-[#221212] border border-[#EF4444] text-[#EF4444] font-bold text-[10px] hover:bg-[#EF4444] hover:text-white transition-colors cursor-pointer inline-flex items-center justify-center gap-1"
            >
              <span v-if="clippingTrimApplied" class="material-symbols-rounded text-[14px]">check</span>
              <span>{{ clippingTrimApplied ? 'Reduksi -6.0 dB Diterapkan' : 'Terapkan Reduksi -6.0 dB dan Atur Ulang' }}</span>
            </button>
          </div>

          <!-- Card 2: Latency & Buffer Underrun -->
          <div class="p-4 bg-[#191917] border border-[#F59E0B]/40 rounded-[8px] space-y-2">
            <div class="flex items-center justify-between">
              <span class="text-[11px] font-bold text-[#F59E0B]">
                Latensi Buffer (<span class="font-mono tabular-nums">{{ activeLatencyMs.toFixed(1) }} ms</span>)
              </span>
              <span class="text-[9px] text-[#A1A1AA]">Target: <span class="font-mono tabular-nums">10.0 ms</span></span>
            </div>
            <div class="text-[11px] text-white">
              Jitter Terdeteksi: <strong><span class="font-mono tabular-nums">{{ droppedAudioFrames }}</span> Frame Audio Terhambat</strong>
            </div>
            <p class="text-[10px] text-[#A1A1AA] leading-relaxed">
              Pilih ukuran jendela analisis FFT di bawah untuk menyeimbangkan latensi dan kestabilan pemrosesan DSP.
            </p>
            <div class="flex gap-1.5 pt-1">
              <button
                v-for="b in ['1024 spl', '2048 spl', '4096 spl']"
                :key="b"
                type="button"
                @click="applyStudioBufferSize(b)"
                class="flex-1 h-7 rounded-[4px] border text-[9px] font-bold cursor-pointer transition-colors"
                :class="selectedBufferSize === b ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]' : 'bg-[#0F0F0F] border-[#282824] text-[#A1A1AA]'"
              >
                {{ b }}
              </button>
            </div>
          </div>
        </div>

        <div class="pt-3 border-t border-[#282824] flex items-center justify-between gap-3">
          <button
            type="button"
            @click="applyClippingAdjustmentAndRetry"
            class="h-10 px-5 rounded-[6px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#191917] font-bold text-xs cursor-pointer"
          >
            Terapkan Penyesuaian dan Ulangi Rekaman
          </button>
          <button
            type="button"
            @click="showClippingModal = false"
            class="h-10 px-4 rounded-[6px] bg-[#191917] hover:bg-[#242422] border border-[#282824] text-white text-xs cursor-pointer"
          >
            Abaikan dan Lanjutkan
          </button>
        </div>
      </div>
    </div>

    <!-- ======================================================== -->
    <!-- 9. MODAL: LARYNGEAL FATIGUE EMERGENCY LOCK (Page 09 69329)-->
    <!-- ======================================================== -->
    <div
      v-if="showFatigueModal"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-md"
      @click.self="showFatigueModal = false"
    >
      <div class="w-full max-w-[680px] bg-[#141413] border border-[#EF4444]/50 rounded-[12px] p-6 shadow-2xl flex flex-col gap-4 text-xs font-sans max-h-[90vh] overflow-y-auto">
        <div class="flex items-center justify-between pb-3 border-b border-[#282824]">
          <div>
            <div class="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-[4px] bg-[#221212] border border-[#EF4444]/40 text-[#EF4444] text-[10px] font-bold mb-1">
              Perlindungan Suara: Deteksi Kelelahan Vokal
            </div>
            <h3 class="text-base font-bold text-white">Istirahat Pita Suara: Sesi Latihan Jeda Sementara</h3>
          </div>
          <button type="button" @click="showFatigueModal = false" class="text-[#A1A1AA] hover:text-white cursor-pointer flex items-center justify-center" aria-label="Tutup">
            <span class="material-symbols-rounded text-[18px]">close</span>
          </button>
        </div>

        <!-- Vocal Rest Countdown -->
        <div class="p-4 rounded-[8px] bg-[#221212] border border-[#EF4444]/40 flex flex-col items-center text-center">
          <span class="text-[10px] font-bold text-red-300">Waktu Istirahat Suara yang Disarankan:</span>
          <div class="text-4xl font-black font-mono tabular-nums tracking-wider my-1 text-[#EF4444]">
            {{ fatigueCountdown }}
          </div>
          <p class="text-[11px] text-red-200">
            Mikrofon studio dijeda untuk memberi waktu pemulihan bagi pita suara Anda.
          </p>
        </div>

        <!-- Clinical Audit Indicators -->
        <div class="space-y-1.5">
          <span class="text-[10px] font-bold text-[#A1A1AA]">Indikator Kelelahan yang Terdeteksi:</span>
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-2 text-[11px]">
            <div class="p-2.5 bg-[#191917] border border-[#282824] rounded-[6px]">
              <span class="text-[10px] text-[#A1A1AA] block">Jitter Nada</span>
              <strong class="text-sm font-bold font-mono tabular-nums" :class="fatigueJitterPct > 1.0 ? 'text-[#EF4444]' : 'text-[#D5FF40]'">
                {{ fatigueJitterPct.toFixed(2) }}%
              </strong>
              <span class="text-[9px] text-[#A1A1AA] block">Batas Aman &lt; 1.0%</span>
            </div>
            <div class="p-2.5 bg-[#191917] border border-[#282824] rounded-[6px]">
              <span class="text-[10px] text-[#A1A1AA] block">Shimmer Volume</span>
              <strong class="text-sm font-bold font-mono tabular-nums" :class="fatigueShimmerPct > 3.0 ? 'text-[#EF4444]' : 'text-[#D5FF40]'">
                {{ fatigueShimmerPct.toFixed(2) }}%
              </strong>
              <span class="text-[9px] text-[#A1A1AA] block">Batas Aman &lt; 3.0%</span>
            </div>
            <div class="p-2.5 bg-[#191917] border border-[#282824] rounded-[6px]">
              <span class="text-[10px] text-[#A1A1AA] block">Durasi Bernyanyi</span>
              <strong class="text-sm font-bold font-mono tabular-nums text-[#F59E0B]">
                {{ formatSessionTime(totalCumulativeSingingSec) }}
              </strong>
              <span class="text-[9px] text-[#A1A1AA] block">Batas Sesi: 45 Menit</span>
            </div>
          </div>
        </div>

        <!-- Laryngeal First-aid -->
        <div class="p-3 bg-[#191917] border border-[#282824] rounded-[6px] space-y-1.5">
          <span class="text-[10px] font-bold text-[#D5FF40] block">Panduan Pemulihan Pita Suara:</span>
          <ul class="text-[11px] text-[#C4C7BA] space-y-1 list-disc list-inside">
            <li><strong>Hidrasi Glotis Intensif:</strong> Minum 250ml air hangat bersuhu ruangan. Hindari es, kafein, dan minyak.</li>
            <li><strong>Istirahat Suara Total (Silence):</strong> Jangan berbisik (berbisik memberi gesekan lebih berat daripada bernyanyi).</li>
            <li><strong>Resonansi Faring Rendah:</strong> Lakukan latihan tiup sedotan (straw phonation) santai 2 menit setelah timer selesai.</li>
          </ul>
        </div>

        <div class="pt-3 border-t border-[#282824] flex items-center justify-between gap-3">
          <button
            type="button"
            @click="showFatigueModal = false; isMuted = true"
            class="h-10 px-5 rounded-[6px] bg-[#EF4444] hover:bg-[#dc2626] text-white font-bold text-xs cursor-pointer"
          >
            Terapkan Pengaturan dan Kunci Mikrofon
          </button>
          <button
            type="button"
            @click="showFatigueModal = false"
            class="h-10 px-4 rounded-[6px] bg-[#191917] hover:bg-[#242422] border border-[#282824] text-[#A1A1AA] hover:text-white text-xs cursor-pointer"
          >
            Emergency Bypass (Coach PIN)
          </button>
        </div>
      </div>
    </div>

    <!-- ======================================================== -->
    <!-- Modal: Vocal Trimmer (FR-010) & Konfirmasi Evaluasi AI   -->
    <!-- ======================================================== -->
    <div
      v-if="showConfirmAnalysisModal"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/82 backdrop-blur-[2px]"
      @click.self="closeConfirmAnalysisModal"
    >
      <div class="w-[600px] max-w-[calc(100vw-32px)] bg-[#141413] border border-[#282824] rounded-[8px] p-5 sm:p-6 shadow-2xl flex flex-col gap-4 font-['Poppins',sans-serif] max-h-[92vh] overflow-y-auto">
        <!-- Header -->
        <div class="flex items-start justify-between pb-3 border-b border-[#282824]">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 rounded-[6px] bg-[#1A2204] border border-[#3E520A] flex items-center justify-center shrink-0">
              <span class="material-symbols-rounded text-[#D5FF40] text-[20px]">content_cut</span>
            </div>
            <div>
              <h2 class="text-sm sm:text-base font-bold text-white">Pemangkasan Audio Rekaman dan Evaluasi AI</h2>
              <p class="text-[11px] text-[#A1A1AA] mt-0.5">
                {{ uploadedFileName ? `Berkas: ${uploadedFileName}` : 'Potong jeda hening di awal/akhir sebelum analisis DSP server' }}
              </p>
            </div>
          </div>
          <button
            type="button"
            class="text-[#A1A1AA] hover:text-white cursor-pointer p-1"
            @click="closeConfirmAnalysisModal"
          >
            <span class="material-symbols-rounded text-[16px]">close</span>
          </button>
        </div>

        <!-- Summary Telemetry Box -->
        <div class="p-3 rounded-[6px] bg-[#0E0E0D] border border-[#282824] grid grid-cols-3 gap-2 text-xs">
          <div>
            <span class="text-[#A1A1AA] text-[10px] block">Durasi Total</span>
            <span class="font-mono tabular-nums text-white font-semibold">{{ trimDurationSec.toFixed(1) }}s</span>
          </div>
          <div>
            <span class="text-[#A1A1AA] text-[10px] block">Rentang Terpilih</span>
            <span class="font-mono tabular-nums text-[#D5FF40] font-semibold">{{ trimmedLengthSec.toFixed(1) }}s</span>
          </div>
          <div>
            <span class="text-[#A1A1AA] text-[10px] block">Balok Nada Live</span>
            <span class="font-bold text-white"><span class="font-mono tabular-nums">{{ detectedNotesList.length }}</span> nada</span>
          </div>
        </div>

        <!-- Interactive 64-Bar Waveform Trimmer -->
        <div v-if="trimWaveformBars.length > 0" class="p-3 rounded-[6px] bg-[#0A0A09] border border-[#282824] space-y-3">
          <div class="flex items-center justify-between text-[11px]">
            <span class="text-[#A1A1AA] font-medium">Bentuk Gelombang Audio</span>
            <button
              type="button"
              @click="toggleTrimPreview"
              class="h-6 px-2.5 rounded-[4px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40] text-[10px] font-semibold text-[#D5FF40] cursor-pointer inline-flex items-center gap-1"
            >
              <span class="material-symbols-rounded text-[13px]">{{ isTrimPreviewPlaying ? 'stop' : 'play_arrow' }}</span>
              <span>{{ isTrimPreviewPlaying ? 'Hentikan Pratinjau' : 'Pratinjau Potongan' }}</span>
            </button>
          </div>

          <div class="h-14 flex items-center justify-between gap-[2px] px-1">
            <span
              v-for="(amp, i) in trimWaveformBars"
              :key="'trim-bar-' + i"
              class="flex-1 rounded-full transition-colors"
              :style="{
                height: `${Math.max(4, Math.round(amp * 48))}px`,
                backgroundColor: isTrimBarSelected(i) ? '#D5FF40' : '#282824'
              }"
            ></span>
          </div>

          <!-- Start & End Trim Sliders -->
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-[11px]">
            <div class="space-y-1">
              <div class="flex justify-between text-[#A1A1AA]">
                <span>Awal Potong (Start)</span>
                <span class="font-mono tabular-nums text-[#D5FF40]">{{ trimStartSec.toFixed(1) }}s</span>
              </div>
              <input
                type="range"
                :min="0"
                :max="Math.max(0.1, trimDurationSec - 0.5)"
                step="0.1"
                :value="trimStartSec"
                @input="onTrimStartInput($event.target.value)"
                class="w-full accent-[#D5FF40] cursor-pointer h-1.5 bg-[#191917] rounded-lg"
              />
            </div>
            <div class="space-y-1">
              <div class="flex justify-between text-[#A1A1AA]">
                <span>Akhir Potong (End)</span>
                <span class="font-mono tabular-nums text-[#D5FF40]">{{ trimEndSec.toFixed(1) }}s</span>
              </div>
              <input
                type="range"
                :min="0.5"
                :max="Math.max(0.5, trimDurationSec)"
                step="0.1"
                :value="trimEndSec"
                @input="onTrimEndInput($event.target.value)"
                class="w-full accent-[#D5FF40] cursor-pointer h-1.5 bg-[#191917] rounded-lg"
              />
            </div>
          </div>

          <p v-if="trimDurationError" class="text-[11px] text-[#EF4444] font-semibold">
            {{ trimDurationError }}
          </p>
        </div>

        <!-- Pipeline Notice -->
        <p class="text-[11px] text-[#A1A1AA] leading-relaxed">
          Audio akan didekode di server dan dianalisis oleh Mesin DSP YIN CMNDF + FFT 3-Pita Resonansi untuk menghasilkan 5 Pilar Skor serta Pitch Anomaly.
        </p>

        <!-- Actions -->
        <div class="flex flex-wrap items-center justify-end gap-2 pt-2 border-t border-[#282824]">
          <button
            type="button"
            class="h-8 px-3 rounded-[4px] bg-[#191917] hover:bg-[#20201E] border border-[#282824] text-[#D4D4D8] hover:text-white text-xs font-medium cursor-pointer transition-colors"
            @click="closeConfirmAnalysisModal"
          >
            Batal
          </button>
          <button
            type="button"
            :disabled="!!trimDurationError"
            class="h-8 px-4 rounded-[4px] text-xs font-semibold transition-colors shadow-sm flex items-center gap-1.5"
            :class="trimDurationError ? 'bg-[#282824] text-[#A1A1AA] cursor-not-allowed' : 'bg-[#D5FF40] hover:bg-[#c6f030] text-[#0F0F0F] cursor-pointer active:scale-95'"
            @click="confirmWithTrim"
          >
            <span>Simpan</span>
            <span class="material-symbols-rounded text-[16px]">arrow_forward</span>
          </button>
        </div>
      </div>
    </div>

    <!-- ======================================================== -->
    <!-- 9B. SCREEN_REPORT_01_PROCESSING: MESIN BIO-AKUSTIK DSP   -->
    <!-- FigCraft 1:1 Exact Screen_Report_01_Processing (Node 8590049286) -->
    <!-- ======================================================== -->
    <div
      v-if="showProcessingModal"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/82 backdrop-blur-[2px]"
    >
      <div class="w-[540px] max-w-[calc(100vw-32px)] bg-[#141413] border border-[#282824] rounded-[8px] p-6 sm:py-6 sm:px-7 shadow-2xl flex flex-col gap-4 font-['Poppins',sans-serif]">
        <!-- Top_Proc: Header + Percentage -->
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-2.5">
            <div class="w-[18px] h-[18px] flex items-center justify-center text-[#D5FF40]">
              <span class="material-symbols-rounded text-[18px] text-[#D5FF40] animate-pulse">graphic_eq</span>
            </div>
            <span class="text-[13.5px] font-semibold text-white">Mesin Bio-Akustik DSP VocalSense</span>
          </div>
          <span class="text-sm font-bold text-[#D5FF40] tabular-nums">{{ processingPercent }}%</span>
        </div>

        <!-- Progress_Track (6px, #282824 track, #D5FF40 fill) -->
        <div class="w-full h-1.5 bg-[#282824] rounded-[3px] overflow-hidden">
          <div
            class="h-full bg-[#D5FF40] rounded-[3px] transition-[width,left,transform,background-color,border-color] duration-300"
            :style="{ width: `${processingPercent}%` }"
          ></div>
        </div>

        <!-- Steps_Box: 4 Real Bio-Diagnostic Steps -->
        <div class="flex flex-col gap-2 pt-1 text-xs font-['Poppins',sans-serif]">
          <!-- Step 1 -->
          <div class="flex items-center justify-between text-[11px]">
            <span :class="processingStep >= 1 ? 'text-[#D4D4D8]' : 'text-[#A1A1AA]'">Membaca data audio dan mengonversi sinyal nada</span>
            <span v-if="processingStep > 1" class="text-[#10B981] font-semibold text-[10.5px] inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-[#10B981]"></span>Selesai</span>
            <span v-else-if="processingStep === 1" class="text-[#D5FF40] font-semibold text-[10.5px] inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] animate-pulse"></span>Sedang Berjalan</span>
            <span v-else class="text-[#52525B] font-semibold text-[10.5px]">Menunggu</span>
          </div>
          <!-- Step 2 -->
          <div class="flex items-center justify-between text-[11px]">
            <span :class="processingStep >= 2 ? 'text-[#D4D4D8]' : 'text-[#A1A1AA]'">Pelacakan Kontur F0 dengan Algoritma YIN DSP</span>
            <span v-if="processingStep > 2" class="text-[#10B981] font-semibold text-[10.5px] inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-[#10B981]"></span>Selesai</span>
            <span v-else-if="processingStep === 2" class="text-[#D5FF40] font-semibold text-[10.5px] inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] animate-pulse"></span>Sedang Berjalan</span>
            <span v-else class="text-[#52525B] font-semibold text-[10.5px]">Menunggu</span>
          </div>
          <!-- Step 3 -->
          <div class="flex items-center justify-between text-[11px]">
            <span :class="processingStep >= 3 ? 'text-[#D4D4D8]' : 'text-[#A1A1AA]'">Menganalisis ketepatan nada dan kestabilan vibrato</span>
            <span v-if="processingStep > 3" class="text-[#10B981] font-semibold text-[10.5px] inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-[#10B981]"></span>Selesai</span>
            <span v-else-if="processingStep === 3" class="text-[#D5FF40] font-semibold text-[10.5px] inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] animate-pulse"></span>Sedang Berjalan</span>
            <span v-else class="text-[#52525B] font-semibold text-[10.5px]">Menunggu</span>
          </div>
          <!-- Step 4 -->
          <div class="flex items-center justify-between text-[11px]">
            <span :class="processingStep >= 4 ? 'text-[#D4D4D8]' : 'text-[#A1A1AA]'">Menyusun grafik 5 pilar dan predikat evaluasi</span>
            <span v-if="processingStep > 4 || processingPercent >= 100" class="text-[#10B981] font-semibold text-[10.5px] inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-[#10B981]"></span>Selesai</span>
            <span v-else-if="processingStep === 4" class="text-[#D5FF40] font-semibold text-[10.5px] inline-flex items-center gap-1.5"><span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] animate-pulse"></span>Sedang Berjalan</span>
            <span v-else class="text-[#52525B] font-semibold text-[10.5px]">Menunggu</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Modal: Wajib Masuk untuk Menyimpan Sesi (Real Build DAW Spec) -->
    <div
      v-if="showLoginToSaveModal"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/85 backdrop-blur-sm"
      @click.self="showLoginToSaveModal = false"
    >
      <div class="w-[520px] max-w-[calc(100vw-32px)] bg-[#141413] border border-[#282824] rounded-[10px] p-6 shadow-2xl flex flex-col gap-4 font-sans">
        <div class="flex items-start justify-between pb-3 border-b border-[#282824]">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 rounded-[6px] bg-[#1A2204] border border-[#3E520A] flex items-center justify-center shrink-0">
              <span class="material-symbols-rounded text-[#D5FF40] text-[20px]">save</span>
            </div>
            <div>
              <h2 class="text-sm font-bold text-white">Wajib Masuk untuk Menyimpan Sesi</h2>
              <p class="text-[11px] text-[#A1A1AA] mt-0.5">Sesi vokal Anda selesai dianalisis oleh DSP YIN v2.4</p>
            </div>
          </div>
          <button
            type="button"
            class="text-[#A1A1AA] hover:text-white cursor-pointer flex items-center justify-center"
            aria-label="Tutup"
            @click="showLoginToSaveModal = false"
          >
            <span class="material-symbols-rounded text-[18px]">close</span>
          </button>
        </div>

        <!-- Summary Tile -->
        <div class="p-3.5 rounded-[6px] bg-[#191917] border border-[#282824] space-y-2">
          <div class="flex items-center justify-between text-xs">
            <span class="text-[#A1A1AA]">Skor Evaluasi Terakhir:</span>
            <span class="font-bold text-[#D5FF40] text-sm">{{ sessionScoreDisplay }}</span>
          </div>
          <div class="flex items-center justify-between text-xs">
            <span class="text-[#A1A1AA]">Durasi Take:</span>
            <span class="font-mono tabular-nums text-white">{{ formatSessionTime(sessionSeconds) }}</span>
          </div>
          <div class="flex items-center justify-between text-xs">
            <span class="text-[#A1A1AA]">Stabilitas Nada:</span>
            <span class="text-[#10B981] font-semibold">{{ stabilityScore }}%</span>
          </div>
        </div>

        <p class="text-xs text-[#A1A1AA] leading-relaxed">
          Anda bebas bernyanyi dan berlatih di Studio dalam <strong>Mode Tamu</strong>. Namun, untuk menyimpan riwayat rekaman sesi ini secara permanen ke cloud dan membuka <strong>Rapor Diagnostik Bio-Akustik 5 Pilar</strong>, Anda wajib masuk ke akun Anda.
        </p>

        <div class="flex items-center justify-end gap-2.5 pt-2 border-t border-[#282824]">
          <button
            type="button"
            class="h-8 px-3 rounded-[4px] bg-[#191917] border border-[#282824] hover:text-white text-xs text-[#A1A1AA] cursor-pointer"
            @click="showLoginToSaveModal = false"
          >
            Lanjut Tanpa Menyimpan
          </button>
          <button
            type="button"
            class="h-8 px-4 rounded-[4px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#0F0F0F] text-xs font-bold flex items-center gap-1.5 transition-[background-color,border-color,color,transform] cursor-pointer shadow-sm active:scale-95"
            @click="goToLoginToSave"
          >
            <span>Masuk dan Simpan Sesi</span>
            <span class="material-symbols-rounded text-[16px]">arrow_forward</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { api, getStoredUser, setStoredUser, getToken, clearAuth, isAdminUser } from '../api/client';
import { detectPitch, freqToNote, freqToMidi, playReferenceTone, computeJitter, NOTE_NAMES } from '../utils/pitch';
import { saveAudioTake } from '@/lib/audioStorage';
import { decodeBlobToAudioBuffer, extractWaveformPeaks, sliceAudioBufferToWavBlob } from '../utils/audioWav';
import DrillDetailModal from '../components/DrillDetailModal.vue';
import StudioBurgerDrawer from '../components/StudioBurgerDrawer.vue';
import UserAvatar from '../components/UserAvatar.vue';

const router = useRouter();
const route = useRoute();

// -------------------------------------------------------------
// Edge Cases & Modal State (Page 09)
// -------------------------------------------------------------
const showMicPermissionModal = ref(false);
const showClippingModal = ref(false);
const showFatigueModal = ref(false);
const showLoginToSaveModal = ref(false);
const pendingTakePayload = ref(null);
const fatigueRestRemainingSec = ref(15 * 60);
let fatigueRestTimer = null;
const fatigueCountdown = computed(() => {
  const m = Math.floor(fatigueRestRemainingSec.value / 60).toString().padStart(2, '0');
  const s = (fatigueRestRemainingSec.value % 60).toString().padStart(2, '0');
  return `${m} : ${s}`;
});
const clipPeakDbfs = ref(0.0);
const clippingEventsCount = ref(0);
const droppedAudioFrames = ref(0);
const fatigueJitterPct = ref(0.0);
const fatigueShimmerPct = ref(0.0);
const totalCumulativeSingingSec = ref(0);
let livePitchHzWindow = [];
let liveRmsAmpWindow = [];
let lastPitchFrameTs = 0;

const clippingTrimApplied = ref(false);
const selectedBufferSize = ref('2048 spl');

function applyStudioBufferSize(label) {
  selectedBufferSize.value = label;
  const parsed = parseInt(label, 10);
  if (parsed && [1024, 2048, 4096].includes(parsed)) {
    activeBufferSize.value = parsed;
    if (analyserNode) {
      analyserNode.fftSize = parsed;
      const sr = audioContext?.sampleRate || 48000;
      const baseLat = (audioContext?.baseLatency || 0.005) * 1000;
      activeLatencyMs.value = Number((baseLat + (parsed / sr) * 1000).toFixed(1));
    }
  }
}

function applyClippingAdjustmentAndRetry() {
  clippingTrimApplied.value = true;
  showClippingModal.value = false;
  clippingEventsCount.value = 0;
  droppedAudioFrames.value = 0;
  handleReRecord();
}

watch(showFatigueModal, (open) => {
  if (fatigueRestTimer) {
    clearInterval(fatigueRestTimer);
    fatigueRestTimer = null;
  }
  if (open) {
    fatigueRestRemainingSec.value = 15 * 60;
    fatigueRestTimer = setInterval(() => {
      if (fatigueRestRemainingSec.value > 0) {
        fatigueRestRemainingSec.value--;
      } else {
        clearInterval(fatigueRestTimer);
        fatigueRestTimer = null;
      }
    }, 1000);
  }
});

// -------------------------------------------------------------
// Solfeggio Catalog & Guided Drills Data
// -------------------------------------------------------------
const DRILL_MODULES = [
  {
    id: 'c-maj-arpeggio',
    title: 'Arpeggio Pentatonik C-Mayor',
    level: 'Pemula',
    category: 'Arpeggio Pentatonik',
    duration: '~2 Menit',
    formula: "Do C4 - Mi E4 - Sol G4 - Do' C5",
    desc: 'Melatih kestabilan interval arpeggio dan kelenturan transisi nada dasar Middle C menuju oktaf tinggi secara presisi.',
    spec: 'Jangkauan: C4-C5, 76 BPM',
    range: 'C4-C5',
    tempo: 76,
    notes: [
      { name: 'C4', freq: 261.63, duration: 1.0 },
      { name: 'E4', freq: 329.63, duration: 1.0 },
      { name: 'G4', freq: 392.00, duration: 1.0 },
      { name: 'C5', freq: 523.25, duration: 1.2 }
    ]
  },
  {
    id: 'diatonic-major-scale',
    title: 'Tangga Nada Diatonik Mayor',
    level: 'Pemula',
    category: 'Skala Diatonik',
    duration: '~3 Menit',
    formula: "Do - Re - Mi - Fa - Sol - La - Si - Do'",
    desc: 'Latihan artikulasi kelincahan 8 nada berurutan untuk memperkokoh penempatan vokal dan konsistensi intonasi.',
    spec: 'Jangkauan: C4-C5, 72 BPM',
    range: 'C4-C5',
    tempo: 72,
    notes: [
      { name: 'C4', freq: 261.63, duration: 0.8 },
      { name: 'D4', freq: 293.66, duration: 0.8 },
      { name: 'E4', freq: 329.63, duration: 0.8 },
      { name: 'F4', freq: 349.23, duration: 0.8 },
      { name: 'G4', freq: 392.00, duration: 0.8 },
      { name: 'A4', freq: 440.00, duration: 0.8 },
      { name: 'B4', freq: 493.88, duration: 0.8 },
      { name: 'C5', freq: 523.25, duration: 1.0 }
    ]
  },
  {
    id: 'octave-leap',
    title: 'Interval Lompatan Oktaf',
    level: 'Mahir',
    category: 'Lompatan Interval',
    duration: '~2.5 Menit',
    formula: "Do C4 - Do' C5 (Lompatan Oktaf)",
    desc: 'Melatih pelepasan ketegangan laring pada lompatan interval 8 nada tanpa menimbulkan ketegangan pada pita suara.',
    spec: 'Jangkauan: Lompatan Oktaf, 70 BPM',
    range: 'C4-C5',
    tempo: 70,
    notes: [
      { name: 'C4', freq: 261.63, duration: 1.2 },
      { name: 'C5', freq: 523.25, duration: 1.4 }
    ]
  },
  {
    id: 'a-minor-triad',
    title: 'Triad Arpeggio Minor A-Minor',
    level: 'Menengah',
    category: 'Triad Minor',
    duration: '~2.5 Menit',
    formula: "La A3 - Do C4 - Mi E4 - La' A4",
    desc: 'Melatih penguasaan emosional tangga nada minor natural dan kestabilan resonansi dada menuju head voice.',
    spec: 'Jangkauan: A3-A4, 74 BPM',
    range: 'A3-A4',
    tempo: 74,
    notes: [
      { name: 'A3', freq: 220.00, duration: 1.0 },
      { name: 'C4', freq: 261.63, duration: 1.0 },
      { name: 'E4', freq: 329.63, duration: 1.0 },
      { name: 'A4', freq: 440.00, duration: 1.2 }
    ]
  },
  {
    id: 'blues-pentatonic',
    title: 'Skala Pentatonik Blues dan Slur',
    level: 'Menengah',
    category: 'Blues dan Mikrotonal',
    duration: '~3 Menit',
    formula: "Do - Mib - Fa - Fa# - Sol - Sib",
    desc: 'Melatih fleksibilitas modulasi blue notes mikrotonal serta transisi vokal halus tanpa putus.',
    spec: 'Jangkauan: C4-Bb4, 68 BPM',
    range: 'C4-A#4',
    tempo: 68,
    notes: [
      { name: 'C4', freq: 261.63, duration: 0.9 },
      { name: 'D#4', freq: 311.13, duration: 0.9 },
      { name: 'F4', freq: 349.23, duration: 0.9 },
      { name: 'F#4', freq: 369.99, duration: 0.9 },
      { name: 'G4', freq: 392.00, duration: 0.9 },
      { name: 'A#4', freq: 466.16, duration: 1.1 }
    ]
  },
  {
    id: 'staccato-agility',
    title: 'Kelincahan Staccato 1 Oktaf',
    level: 'Mahir',
    category: 'Staccato dan Kelincahan',
    duration: '~2 Menit',
    formula: 'Staccato Arpeggio C-Mayor (C4-C5)',
    desc: 'Melatih kontrol penutupan pita suara cepat dan pelepasan nafas ritmis tanpa ketegangan leher.',
    spec: 'Jangkauan: C4-C5, 88 BPM',
    range: 'C4-C5',
    tempo: 88,
    notes: [
      { name: 'C4', freq: 261.63, duration: 0.4 },
      { name: 'E4', freq: 329.63, duration: 0.4 },
      { name: 'G4', freq: 392.00, duration: 0.4 },
      { name: 'C5', freq: 523.25, duration: 0.6 }
    ]
  }
];

// -------------------------------------------------------------
// State Management & Real Auth Integration
// -------------------------------------------------------------
const studioMode = ref('daw'); // 'daw' | 'solfeggio'
const selectedFilter = ref('Semua');
const selectedDrill = ref(null);
const activeDrill = ref(null);
const drillPhase = ref(null); // 'listen' | 'sing' | 'summary'
const drillScore = ref(0);
const activeDrillNoteIndex = ref(-1);

const _SOLFEGE_MAP = {
  C: 'Do', 'C#': 'Di', D: 'Re', 'D#': 'Ri', E: 'Mi', F: 'Fa',
  'F#': 'Fi', G: 'Sol', 'G#': 'Si', A: 'La', 'A#': 'Li', B: 'Ti',
};

const drillGuideBlocks = computed(() => {
  const notes = activeDrill.value?.notes;
  if (!Array.isArray(notes) || notes.length === 0) return [];
  let cursor = 0.25; // slight lead-in so first note is clearly visible
  return notes.map((n, index) => {
    const dur = Math.max(0.35, Number(n.duration) || 0.8);
    const midiNote = Number.isFinite(Number(n.midi)) && Number(n.midi) > 0
      ? Math.round(Number(n.midi))
      : freqToMidi(Number(n.freq) || 261.63);
    const pitchClass = String(n.name || 'C4').replace(/-?\d+$/, '');
    const block = {
      index,
      name: n.name || 'C4',
      solfege: n.solfeggio || _SOLFEGE_MAP[pitchClass] || pitchClass,
      midiNote: midiNote > 0 ? midiNote : 60,
      startTime: cursor,
      duration: dur,
    };
    cursor += dur + 0.2;
    return block;
  });
});

const currentActiveGuideBlock = computed(() => {
  const blocks = drillGuideBlocks.value;
  if (blocks.length === 0) return null;
  if (drillPhase.value === 'listen' && activeDrillNoteIndex.value >= 0) {
    return blocks[activeDrillNoteIndex.value] || null;
  }
  if (drillPhase.value === 'sing') {
    const t = sessionSeconds.value;
    return blocks.find((b) => t >= b.startTime - 0.1 && t <= b.startTime + b.duration + 0.1) || null;
  }
  return null;
});

function exitActiveDrill() {
  clearDrillTimers();
  activeDrill.value = null;
  drillPhase.value = null;
  activeDrillNoteIndex.value = -1;
}
const micDisconnected = ref(false);
const drillModules = ref([...DRILL_MODULES]);
const catalogSystemConfig = ref(null);
const catalogUserSummary = ref(null);
let activeDrillTimers = [];

function clearDrillTimers() {
  activeDrillTimers.forEach((id) => clearTimeout(id));
  activeDrillTimers = [];
}

async function hydrateDrillCatalog() {
  if (!isLoggedIn.value) return;
  try {
    const res = await api.getDrillsCatalog();
    if (Array.isArray(res?.drills) && res.drills.length > 0) {
      drillModules.value = res.drills;
    }
    if (res?.system_config) catalogSystemConfig.value = res.system_config;
    if (res?.user_summary) catalogUserSummary.value = res.user_summary;
  } catch {}
}

const filteredDrills = computed(() => {
  if (selectedFilter.value === 'Semua') return drillModules.value;
  return drillModules.value.filter(d => d.level === selectedFilter.value);
});

function openSolfeggioCatalog() {
  studioMode.value = 'solfeggio';
  isNavOpen.value = false;
  hydrateDrillCatalog();
}

function retryMicConnection() {
  micDisconnected.value = false;
  toggleRecord();
}

async function evaluateActiveDrill(drill) {
  const targetNames = (drill?.notes || []).map((n) => n.name);
  const sungNames = detectedNotesList.value.map((b) => b.note);
  let computedScore = 0;

  if (targetNames.length > 0 && isLoggedIn.value) {
    try {
      const res = await api.evaluateDrill(drill.id, targetNames, sungNames);
      if (typeof res?.accuracy_pct === 'number') {
        computedScore = res.accuracy_pct;
      }
    } catch {}
  }

  if (computedScore === 0 && sungNames.length > 0 && targetNames.length > 0) {
    let matches = 0;
    targetNames.forEach((t, idx) => {
      const s = sungNames[idx] || '';
      if (s.toUpperCase() === t.toUpperCase()) matches++;
    });
    computedScore = Math.round((matches / targetNames.length) * 1000) / 10;
  }

  drillScore.value = computedScore;
  const grade = computedScore >= 90 ? 'Grade A' : (computedScore >= 80 ? 'Grade B' : 'Grade C');
  sessionScoreDisplay.value = `${computedScore.toFixed(1)}% (${grade})`;
}

async function startDrill(drill) {
  clearDrillTimers();
  selectedDrill.value = null;
  activeDrill.value = drill;
  studioMode.value = 'daw';
  drillPhase.value = 'listen';
  activeDrillNoteIndex.value = -1;

  // Phase 1: Listen - sequentially play reference notes & light up guide blocks
  if (drill.notes && drill.notes.length > 0) {
    let delay = 250;
    drill.notes.forEach((n, idx) => {
      const tNote = setTimeout(() => {
        activeDrillNoteIndex.value = idx;
        playReferenceTone(n.freq, n.duration, 'triangle');
        currentNote.value = n.name;
        currentFreq.value = n.freq;
      }, delay);
      activeDrillTimers.push(tNote);
      delay += (n.duration * 1000) + 200;
    });

    const totalSingMs = Math.max(5000, delay + 1200);

    // Move to Phase 2: Sing
    const tSing = setTimeout(() => {
      activeDrillNoteIndex.value = -1;
      drillPhase.value = 'sing';
      if (!isRecording.value) {
        toggleRecord();
      }

      // Conclude after full melody duration passes on the Piano Roll
      const tEval = setTimeout(async () => {
        if (isRecording.value) {
          await toggleRecord();
        }
        await evaluateActiveDrill(drill);
        drillPhase.value = 'summary';
      }, totalSingMs);
      activeDrillTimers.push(tEval);
    }, delay + 500);
    activeDrillTimers.push(tSing);
  }
}
// -------------------------------------------------------------
const isNavOpen = ref(false);
const isPlaying = ref(false);
const isRecording = ref(false);
const isAnalyzing = ref(false);
const isLoopActive = ref(false);
const isMetronomeActive = ref(false);
const isMuted = ref(false);
const isSolo = ref(false);
const inspectorTab = ref('pitch'); // 'pitch' | 'fx' | 'report'

const isPerformanceHudActive = ref(true);
const maxFreeRecordingDuration = 60; // 60 detik batas free tier
const isNearFreeLimit = computed(() => {
  const isFree = !storedUser.value?.tier || storedUser.value?.tier.toLowerCase() === 'free';
  return isRecording.value && isFree && sessionSeconds.value >= 50 && sessionSeconds.value < maxFreeRecordingDuration;
});
const freeRemainingSecs = computed(() => Math.max(0, maxFreeRecordingDuration - sessionSeconds.value));

const lastRecordedAudioBlob = ref(null);
const recordedAudioUrl = ref(null);
const showConfirmAnalysisModal = ref(false);

const isReviewStage = computed(() => {
  return !isRecording.value && (detectedNotesList.value.length > 0 || lastRecordedAudioBlob.value !== null);
});

// -------------------------------------------------------------
// DAW Physical Keyboard Accelerator Controls
// -------------------------------------------------------------
function handleStudioKeydown(e) {
  const activeEl = document.activeElement;
  const isInput = activeEl && (
    activeEl.tagName === 'INPUT' ||
    activeEl.tagName === 'TEXTAREA' ||
    activeEl.tagName === 'SELECT' ||
    activeEl.isContentEditable
  );
  if (isInput) return;

  // Space -> Play / Pause
  if (e.code === 'Space') {
    e.preventDefault();
    togglePlay();
    return;
  }

  // R -> Record / Stop
  if (e.key === 'r' || e.key === 'R') {
    e.preventDefault();
    toggleRecord();
    return;
  }

  // 0 or Enter -> Rewind to 00:00
  if (e.key === '0' || e.key === 'Enter') {
    e.preventDefault();
    rewindSession();
    return;
  }

  // M -> Toggle Metronome
  if (e.key === 'm' || e.key === 'M') {
    e.preventDefault();
    toggleMetronome();
    return;
  }

  // H -> Toggle Performance HUD
  if (e.key === 'h' || e.key === 'H') {
    e.preventDefault();
    isPerformanceHudActive.value = !isPerformanceHudActive.value;
    return;
  }

  // Esc -> Close any open modals/drawers
  if (e.key === 'Escape') {
    isNavOpen.value = false;
    showConfirmAnalysisModal.value = false;
    showMicPermissionModal.value = false;
    showClippingModal.value = false;
    showFatigueModal.value = false;
    showLoginToSaveModal.value = false;
    selectedModule.value = null;
  }
}

const selectedModule = ref(null);
const showProcessingModal = ref(false);
const processingPercent = ref(0);
const processingStep = ref(1);

const sessionSeconds = ref(0);
const currentElapsedSec = ref(0);
const currentBar = ref(1);
const currentBeat = ref(1);

const barWidthPx = ref(130);
const totalBarsCount = ref(8);
const totalRunwayWidthPx = computed(() => totalBarsCount.value * barWidthPx.value);

const rulerScrollRef = ref(null);
const pianoRollScrollRef = ref(null);
const pianoRollRef = pianoRollScrollRef;

const playheadPosPx = computed(() => {
  const sec = isLoopActive.value ? (currentElapsedSec.value % 24.0) : currentElapsedSec.value;
  return (sec / 3.0) * barWidthPx.value;
});
const playheadPercent = computed(() => (totalRunwayWidthPx.value > 0 ? (playheadPosPx.value / totalRunwayWidthPx.value) * 100 : 0));

const currentNote = ref('--');
const currentFreq = ref(0.0);
const currentCents = ref(0);
const activeVocalRegister = ref('Siaga');
const detectedNotesList = ref([]);

// Overlap-free, duration-proportional layout for live Piano Roll note blocks
const renderedPitchBlocks = computed(() => {
  const pxPerSec = barWidthPx.value / 3.0;
  const items = detectedNotesList.value
    .map((b, idx) => {
      const leftPx = Math.max(0, b.startTime * pxPerSec);
      const rawWidthPx = Math.max(6, b.duration * pxPerSec);
      return {
        ...b,
        renderKey: `${idx}-${b.midiNote}-${b.startTime.toFixed(3)}`,
        leftPx,
        widthPx: rawWidthPx,
      };
    })
    .sort((a, b) => a.leftPx - b.leftPx);

  const lastByMidi = new Map();
  for (const item of items) {
    const prev = lastByMidi.get(item.midiNote);
    if (prev && prev.leftPx + prev.widthPx > item.leftPx - 2) {
      prev.widthPx = Math.max(4, item.leftPx - prev.leftPx - 2);
    }
    lastByMidi.set(item.midiNote, item);
  }
  return items;
});
const stabilityScore = ref(null);
const jitterCents = ref(null);
const vibratoRateHz = ref(null);
const vibratoExtentCents = ref(null);
const activePitchSamples = ref(0);
const sessionScoreDisplay = ref('--');

const stabilityStatusLabel = computed(() => {
  if (stabilityScore.value === null) {
    return isRecording.value ? 'Menunggu F0...' : 'Siaga (±20c Ref)';
  }
  if (stabilityScore.value >= 85) return 'Sangat Stabil';
  if (stabilityScore.value >= 70) return 'Cukup Stabil';
  return 'Perlu Kontrol';
});

const stabilityBadgeClass = computed(() => {
  if (stabilityScore.value === null) return 'text-[#A1A1AA]';
  if (stabilityScore.value >= 85) return 'text-[#D5FF40]';
  if (stabilityScore.value >= 70) return 'text-[#F59E0B]';
  return 'text-[#EF4444]';
});

const stabilityDotClass = computed(() => {
  if (stabilityScore.value === null) {
    return isRecording.value ? 'bg-[#D5FF40] animate-pulse' : 'bg-[#52525B]';
  }
  if (stabilityScore.value >= 85) return'bg-[#D5FF40]';
  if (stabilityScore.value >= 70) return 'bg-[#F59E0B]';
  return 'bg-[#EF4444]';
});

const signalDbfs = ref('-54.2');
const signalPercent = ref(8);

const savedReportId = ref(null);
const savedReportsList = ref([]);
const quotaError = ref(null);
const analysisErrorBanner = ref(null);

// FR-009 Upload & FR-010 Vocal Trimmer state
const audioUploadInputRef = ref(null);
const uploadedFileName = ref('');
const trimWaveformBars = ref([]);
const trimDurationSec = ref(0);
const trimStartSec = ref(0);
const trimEndSec = ref(0);
const isTrimPreviewPlaying = ref(false);
let trimAudioBuffer = null;
let trimPreviewSource = null;
let trimPreviewCtx = null;

const trimmedLengthSec = computed(() => Math.max(0, trimEndSec.value - trimStartSec.value));
const trimDurationError = computed(() => {
  if (trimDurationSec.value >= 3.0 && trimmedLengthSec.value < 3.0) {
    return 'Durasi hasil pemangkasan minimal 3.0 detik (SDD AD-10).';
  }
  return '';
});

const vibratoCanvasRef = ref(null);
const TRACE_CAPACITY = 150;
let pitchTraceBuffer = [];
let vibratoResizeObserver = null;
let consecutiveSilenceFrames = 0;
let consecutiveClipFrames = 0;
let transportTimer = null;
let audioContext = null;
let inputGainNode = null;
let analyserNode = null;
let micStream = null;
let mediaRecorder = null;
let recordedAudioChunks = [];
let lastMetronomeBeatKey = '';

// Real Hardware Microphone & Audio Devices State
const audioInputDevices = ref([]);
const selectedAudioDeviceId = ref('');
const activeMicDeviceLabel = ref(getStoredUser()?.calibratedHardware || 'Mikrofon Sistem');

function formatDeviceLabel(label) {
  if (!label) return 'Mikrofon Sistem';
  return label.replace(/\s*\([0-9a-fA-F]{4}:[0-9a-fA-F]{4}\)/g, '').trim();
}

const cleanMicDeviceLabel = computed(() => formatDeviceLabel(activeMicDeviceLabel.value));
const activeSampleRateKhz = ref(48);
const activeBufferSize = ref(2048);
const activeLatencyMs = ref(Number(getStoredUser()?.calibratedLatency || 10.7));

async function refreshAudioDevices() {
  try {
    const cached = getStoredUser();
    if (cached?.calibratedHardware && activeMicDeviceLabel.value === 'Mikrofon Sistem') {
      activeMicDeviceLabel.value = cached.calibratedHardware;
    }
    if (cached?.calibratedLatency) {
      activeLatencyMs.value = Number(cached.calibratedLatency);
    }
    if (navigator.mediaDevices?.enumerateDevices) {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const inputs = devices.filter((d) => d.kind === 'audioinput');
      audioInputDevices.value = inputs;
      if (inputs.length > 0) {
        const found = inputs.find((d) => d.deviceId === selectedAudioDeviceId.value) || inputs[0];
        if (found) {
          if (!selectedAudioDeviceId.value) selectedAudioDeviceId.value = found.deviceId;
          if (found.label) activeMicDeviceLabel.value = found.label;
        }
      }
    }
  } catch (e) {
    console.warn('[Audio Devices] Enumerate failed:', e);
  }
}

async function switchAudioInputDevice(deviceId) {
  selectedAudioDeviceId.value = deviceId;
  const found = audioInputDevices.value.find((d) => d.deviceId === deviceId);
  if (found && found.label) {
    activeMicDeviceLabel.value = found.label;
  }
  if (isRecording.value) {
    await initMicrophoneAndRecorder();
  }
}

// Real User Profile Info & Login Detection
const storedUser = ref(getStoredUser());
const isLoggedIn = computed(() => !!storedUser.value || !!getToken());
const currentUserName = computed(() => storedUser.value?.name || 'Tamu');
const currentUserTier = computed(() => {
  const t = storedUser.value?.tier;
  if (!t || t.toLowerCase() === 'free') return 'Konservatori Free';
  if (t.toLowerCase() === 'pro') return 'Pro Vokal';
  return 'Institusi Premium';
});
const currentUserInitials = computed(() => {
  if (!isLoggedIn.value) return '';
  const name = currentUserName.value;
  const parts = name.trim().split(/\s+/);
  if (parts.length >= 2) {
    return (parts[0][0] + parts[1][0]).toUpperCase();
  }
  return name.slice(0, 2).toUpperCase() || 'VS';
});
const currentUserAvatar = computed(() => storedUser.value?.avatar_url || null);

const isAdmin = computed(() => isAdminUser(storedUser.value));

const isFreeUser = computed(() => {
  const t = storedUser.value?.tier;
  return (!t || t.toLowerCase() === 'free') && !isAdmin.value;
});
const totalSavedTakes = computed(() => (savedReportsList.value ? savedReportsList.value.length : 0));
const nextSessionCode = computed(() => String(totalSavedTakes.value + 1).padStart(2, '0'));
const currentSessionLabel = computed(() => `Sesi Vokal #${nextSessionCode.value} - Vokal Lead`);
const defaultTakeTitle = computed(() => `Sesi Vokal #${nextSessionCode.value}`);
const freeTakesRemaining = computed(() => Math.max(0, 3 - totalSavedTakes.value));
const isFreeQuotaExhausted = computed(() => isFreeUser.value && totalSavedTakes.value >= 3);

watch(isNavOpen, (open) => {
  if (open) syncAuthSession();
});

// Dynamic key height calculation for responsive flexing
const keyHeight = computed(() => {
  if (pianoRollRef.value && pianoRollRef.value.clientHeight > 0) {
    return pianoRollRef.value.clientHeight / 16;
  }
  return 33.5;
});

// Auth Verification and Logout
function syncAuthSession() {
  storedUser.value = getStoredUser();
}

async function checkAuthSession() {
  syncAuthSession();
  const token = getToken();
  if (token) {
    try {
      const res = await api.getMe();
      const userData = res?.user || res;
      if (userData && userData.name) {
        const merged = { ...(storedUser.value || {}), ...userData };
        storedUser.value = merged;
        setStoredUser(merged);
      }
    } catch (err) {
      console.warn('[VocalSense] Token verification check:', err);
      // Only clear auth on true 401 Unauthorized, never on network error or runtime exceptions
      if (err?.status === 401) {
        clearAuth();
        storedUser.value = null;
      }
    }
  }
}

async function handleLogout() {
  try {
    await api.logout();
  } catch {}
  clearAuth();
  storedUser.value = null;
  isNavOpen.value = false;
}

// -------------------------------------------------------------
// Vocal Fach & Octave Range Presets
// -------------------------------------------------------------
const RANGE_OPTIONS = [
  { id: 'tenor', name: 'A2-C5 (Pria / Tenor / Bariton)', topMidi: 72, bottomMidi: 45, label: 'A2-C5' },
  { id: 'auto', name: 'Adaptif Otomatis (Ikuti Vokal)', topMidi: 72, bottomMidi: 45, label: 'Adaptif' },
  { id: 'universal', name: 'A3-C5 (Standar Vokal, 16 Nada)', topMidi: 72, bottomMidi: 57, label: 'A3-C5' },
  { id: 'soprano', name: 'F3-A5 (Wanita / Alto / Sopran)', topMidi: 81, bottomMidi: 53, label: 'F3-A5' },
  { id: 'bass', name: 'C2-E4 (Bass Rendah)', topMidi: 64, bottomMidi: 36, label: 'C2-E4' },
];

const savedStudioRange = localStorage.getItem('vs_studio_range');
const initialRange = (savedStudioRange && RANGE_OPTIONS.some(r => r.id === savedStudioRange)) ? savedStudioRange : 'tenor';
const selectedRangeId = ref(initialRange);
const initialRangeOpt = RANGE_OPTIONS.find(r => r.id === initialRange) || RANGE_OPTIONS[0];
const activeTopMidi = ref(initialRangeOpt.topMidi);
const activeBottomMidi = ref(initialRangeOpt.bottomMidi);

const savedStudioGate = localStorage.getItem('vs_studio_gate');
const micNoiseGateDbfs = ref(savedStudioGate ? Number(savedStudioGate) : -40); // Vocal studio noise gate threshold (-40 dBFS)

watch(micNoiseGateDbfs, (val) => {
  localStorage.setItem('vs_studio_gate', val.toString());
});

const activeRangeObj = computed(() => {
  return RANGE_OPTIONS.find(r => r.id === selectedRangeId.value) || RANGE_OPTIONS[0];
});

function applyRangeSelection(rangeId) {
  selectedRangeId.value = rangeId;
  localStorage.setItem('vs_studio_range', rangeId);
  const opt = RANGE_OPTIONS.find(r => r.id === rangeId);
  if (opt && opt.topMidi && opt.bottomMidi) {
    activeTopMidi.value = opt.topMidi;
    activeBottomMidi.value = opt.bottomMidi;
  }
}

function ensureMidiInRange(midiNote) {
  if (selectedRangeId.value !== 'auto') return;
  if (midiNote > activeTopMidi.value && midiNote <= 84) {
    activeTopMidi.value = midiNote + 1;
  }
  if (midiNote < activeBottomMidi.value && midiNote >= 36) {
    activeBottomMidi.value = midiNote - 1;
  }
}

// Generates accurate chromatic keys from topMidi down to bottomMidi (Clean, zero tags)
const pianoKeys = computed(() => {
  const keys = [];
  const top = activeTopMidi.value;
  const bottom = activeBottomMidi.value;

  for (let m = top; m >= bottom; m--) {
    const noteClass = NOTE_NAMES[((m % 12) + 12) % 12];
    const octave = Math.floor(m / 12) - 1;
    const name = `${noteClass}${octave}`;
    const isBlack = name.includes('#');

    keys.push({
      id: m,
      midi: m,
      name,
      isBlack
    });
  }
  return keys;
});

function getMidiKeyIndex(midiNote) {
  const keys = pianoKeys.value;
  if (!keys || keys.length === 0) return 0;
  const idx = keys.findIndex(k => k.midi === midiNote);
  if (idx !== -1) return idx;

  // Clamp if out of visible bounds
  if (midiNote > keys[0].midi) return 0;
  if (midiNote < keys[keys.length - 1].midi) return keys.length - 1;
  return 0;
}

// 56 Real Waveform Dynamics Bars (initialized quiet)
const pcmLevels = ref(Array.from({ length: 56 }, () => 0.04));

// -------------------------------------------------------------
// Computed
// -------------------------------------------------------------
const formattedTime = computed(() => {
  const totalSecs = currentElapsedSec.value;
  const mins = Math.floor(totalSecs / 60).toString().padStart(2, '0');
  const secs = Math.floor(totalSecs % 60).toString().padStart(2, '0');
  const ms = Math.floor((totalSecs % 1) * 1000).toString().padStart(3, '0');
  return `${mins}:${secs}.${ms}`;
});

// -------------------------------------------------------------
// Methods: Transport Controls (Real DAW Continuous Recording)
// -------------------------------------------------------------
let transportStartTime = 0;
let transportAnimId = null;

function syncRulerScroll() {
  if (rulerScrollRef.value && pianoRollScrollRef.value) {
    rulerScrollRef.value.scrollLeft = pianoRollScrollRef.value.scrollLeft;
  }
}

function updateBarWidth() {
  if (pianoRollScrollRef.value) {
    const width = pianoRollScrollRef.value.clientWidth;
    if (width > 0) {
      barWidthPx.value = Math.max(120, Math.floor(width / 8));
    }
  }
}

function playMetronomeClick(beatNumber) {
  try {
    if (!audioContext || audioContext.state === 'closed') {
      audioContext = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioContext.state === 'suspended') {
      audioContext.resume().catch(() => {});
    }
    const osc = audioContext.createOscillator();
    const gain = audioContext.createGain();
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(beatNumber === 1 ? 1046.5 : 784.0, audioContext.currentTime);
    gain.gain.setValueAtTime(0.18, audioContext.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, audioContext.currentTime + 0.045);
    osc.connect(gain);
    gain.connect(audioContext.destination);
    osc.start();
    osc.stop(audioContext.currentTime + 0.05);
  } catch {}
}

function updateTransportLoop() {
  if (!isPlaying.value && !isRecording.value) return;

  const now = performance.now();
  const elapsedSec = (now - transportStartTime) / 1000;
  sessionSeconds.value = Math.floor(elapsedSec);
  currentElapsedSec.value = elapsedSec;

  // Free Tier 60s hard limit check with auto-stop
  const isFree = !storedUser.value?.tier || storedUser.value?.tier.toLowerCase() === 'free';
  if (isRecording.value && isFree && sessionSeconds.value >= maxFreeRecordingDuration) {
    toggleRecord();
    return;
  }

  const bpm = activeDrill.value?.tempo || 80;
  const secPerBeat = 60.0 / bpm;

  if (isLoopActive.value) {
    const LOOP_SECS = 24.0;
    const loopSec = elapsedSec % LOOP_SECS;
    const totalBeats = loopSec / secPerBeat;
    currentBar.value = Math.floor(totalBeats / 4) + 1;
    currentBeat.value = Math.floor(totalBeats % 4) + 1;
  } else {
    const totalBeats = elapsedSec / secPerBeat;
    currentBar.value = Math.floor(totalBeats / 4) + 1;
    currentBeat.value = Math.floor(totalBeats % 4) + 1;

    if (currentBar.value + 2 > totalBarsCount.value) {
      totalBarsCount.value = currentBar.value + 2;
    }

    if (pianoRollScrollRef.value) {
      const container = pianoRollScrollRef.value;
      const viewportWidth = container.clientWidth;
      const headPx = playheadPosPx.value;
      if (headPx > container.scrollLeft + viewportWidth - 80) {
        container.scrollLeft = headPx - (viewportWidth * 0.6);
        syncRulerScroll();
      }
    }
  }

  if (isMetronomeActive.value) {
    const beatKey = `${currentBar.value}-${currentBeat.value}`;
    if (beatKey !== lastMetronomeBeatKey) {
      lastMetronomeBeatKey = beatKey;
      playMetronomeClick(currentBeat.value);
    }
  }

  transportAnimId = requestAnimationFrame(updateTransportLoop);
}

let reviewAudioElement = null;

function formatSessionTime(totalSecs) {
  const s = Math.max(0, Math.floor(totalSecs || 0));
  const mins = Math.floor(s / 60).toString().padStart(2, '0');
  const secs = (s % 60).toString().padStart(2, '0');
  return `${mins}:${secs}`;
}

function playRecordedAudio() {
  if (!recordedAudioUrl.value) return;
  if (!reviewAudioElement) {
    reviewAudioElement = new Audio();
    reviewAudioElement.onended = () => {
      isPlaying.value = false;
      stopTransportClock();
    };
  }
  reviewAudioElement.src = recordedAudioUrl.value;
  reviewAudioElement.currentTime = currentElapsedSec.value;
  reviewAudioElement.play().catch(e => console.warn('[VocalSense] Audio play notice:', e));
}

function pauseRecordedAudio() {
  if (reviewAudioElement) {
    reviewAudioElement.pause();
  }
}

function handleReRecord() {
  pauseRecordedAudio();
  stopTrimPreview();
  if (recordedAudioUrl.value) {
    URL.revokeObjectURL(recordedAudioUrl.value);
    recordedAudioUrl.value = null;
  }
  lastRecordedAudioBlob.value = null;
  uploadedFileName.value = '';
  trimAudioBuffer = null;
  trimWaveformBars.value = [];
  pcmLevels.value = Array.from({ length: 56 }, () => 0.04);
  detectedNotesList.value = [];
  activeNoteBlock = null;
  savedReportId.value = null;
  pendingTakePayload.value = null;
  quotaError.value = null;
  analysisErrorBanner.value = null;
  sessionScoreDisplay.value = '--';
  rewindSession();
}

function triggerAudioUpload() {
  quotaError.value = null;
  analysisErrorBanner.value = null;
  if (audioUploadInputRef.value) {
    audioUploadInputRef.value.value = '';
    audioUploadInputRef.value.click();
  }
}

async function prepareTrimmerFromBlob(blob) {
  trimAudioBuffer = null;
  trimWaveformBars.value = [];
  trimDurationSec.value = Math.max(0, sessionSeconds.value || 0);
  trimStartSec.value = 0;
  trimEndSec.value = trimDurationSec.value;
  if (!blob) return;
  try {
    const buf = await decodeBlobToAudioBuffer(blob);
    trimAudioBuffer = buf;
    trimDurationSec.value = Number(buf.duration.toFixed(2));
    trimStartSec.value = 0;
    trimEndSec.value = Number(buf.duration.toFixed(2));
    trimWaveformBars.value = extractWaveformPeaks(buf, 64);
    pcmLevels.value = extractWaveformPeaks(buf, 56);
    if (buf.duration > 0) {
      sessionSeconds.value = Math.max(1, Math.round(buf.duration));
    }
  } catch (err) {
    console.warn('[VocalSense Trimmer] Decode notice:', err);
  }
}

async function handleAudioFileUpload(e) {
  const file = e.target?.files?.[0];
  if (!file) return;

  if (isFreeQuotaExhausted.value) {
    quotaError.value = 'Batas Free Trial (3x rekaman & simpan) telah habis. Silakan tingkatkan ke Pro Studio untuk mengunggah berkas vokal atau merekam tanpa batas.';
    return;
  }

  const allowedExt = /\.(wav|mp3|m4a|webm|ogg)$/i;
  if (!allowedExt.test(file.name) && !String(file.type || '').startsWith('audio/')) {
    quotaError.value = 'Format berkas tidak didukung. Gunakan format WAV, MP3, M4A, OGG, atau WebM.';
    return;
  }
  if (file.size > 25 * 1024 * 1024) {
    quotaError.value = `Ukuran berkas (${(file.size / (1024 * 1024)).toFixed(1)} MB) melebihi batas maksimal 25 MB.`;
    return;
  }

  try {
    const buf = await decodeBlobToAudioBuffer(file);
    if (recordedAudioUrl.value) URL.revokeObjectURL(recordedAudioUrl.value);
    lastRecordedAudioBlob.value = file;
    recordedAudioUrl.value = URL.createObjectURL(file);
    uploadedFileName.value = file.name;
    detectedNotesList.value = [];
    savedReportId.value = null;
    sessionSeconds.value = Math.max(1, Math.round(buf.duration));
    trimAudioBuffer = buf;
    trimDurationSec.value = Number(buf.duration.toFixed(2));
    trimStartSec.value = 0;
    trimEndSec.value = Number(buf.duration.toFixed(2));
    trimWaveformBars.value = extractWaveformPeaks(buf, 64);
    pcmLevels.value = extractWaveformPeaks(buf, 56);
    showConfirmAnalysisModal.value = true;
  } catch (err) {
    quotaError.value = 'Gagal membaca berkas audio. Pastikan berkas audio valid dan tidak rusak.';
  }
}

function isTrimBarSelected(barIdx) {
  if (trimDurationSec.value <= 0) return true;
  const ratio = barIdx / Math.max(1, trimWaveformBars.value.length - 1);
  const t = ratio * trimDurationSec.value;
  return t >= trimStartSec.value && t <= trimEndSec.value;
}

function onTrimStartInput(val) {
  const num = Number(val);
  trimStartSec.value = Math.max(0, Math.min(num, trimEndSec.value - 0.5));
}

function onTrimEndInput(val) {
  const num = Number(val);
  trimEndSec.value = Math.min(trimDurationSec.value, Math.max(num, trimStartSec.value + 0.5));
}

function stopTrimPreview() {
  if (trimPreviewSource) {
    try { trimPreviewSource.stop(); } catch {}
    trimPreviewSource = null;
  }
  if (trimPreviewCtx) {
    try { trimPreviewCtx.close(); } catch {}
    trimPreviewCtx = null;
  }
  isTrimPreviewPlaying.value = false;
}

function toggleTrimPreview() {
  if (isTrimPreviewPlaying.value) {
    stopTrimPreview();
    return;
  }
  if (!trimAudioBuffer) return;
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    trimPreviewCtx = new AudioCtx();
    const src = trimPreviewCtx.createBufferSource();
    src.buffer = trimAudioBuffer;
    src.connect(trimPreviewCtx.destination);
    const dur = Math.max(0.1, trimEndSec.value - trimStartSec.value);
    src.onended = () => {
      isTrimPreviewPlaying.value = false;
    };
    isTrimPreviewPlaying.value = true;
    src.start(0, trimStartSec.value, dur);
    trimPreviewSource = src;
  } catch {
    isTrimPreviewPlaying.value = false;
  }
}

function closeConfirmAnalysisModal() {
  stopTrimPreview();
  showConfirmAnalysisModal.value = false;
}

async function openConfirmationModal() {
  if (savedReportId.value) {
    router.push(`/report?session_id=${savedReportId.value}`);
    return;
  }
  if (detectedNotesList.value.length === 0 && !lastRecordedAudioBlob.value) {
    alert('Belum ada data rekaman vokal untuk dianalisis. Silakan rekam atau unggah audio terlebih dahulu.');
    return;
  }
  if (lastRecordedAudioBlob.value && !trimAudioBuffer) {
    await prepareTrimmerFromBlob(lastRecordedAudioBlob.value);
  }
  showConfirmAnalysisModal.value = true;
}

async function confirmWithoutTrim() {
  stopTrimPreview();
  showConfirmAnalysisModal.value = false;
  const fname = uploadedFileName.value || 'studio_session_take.webm';
  await finalizeRecordingSubmission(lastRecordedAudioBlob.value, fname);
}

async function confirmWithTrim() {
  if (trimDurationError.value) return;
  if (!trimAudioBuffer) {
    await confirmWithoutTrim();
    return;
  }
  stopTrimPreview();
  showConfirmAnalysisModal.value = false;
  const startS = trimStartSec.value;
  const endS = trimEndSec.value;
  const wavBlob = sliceAudioBufferToWavBlob(trimAudioBuffer, startS, endS);
  const newDur = Math.max(1, Math.round(endS - startS));
  sessionSeconds.value = newDur;
  lastRecordedAudioBlob.value = wavBlob;
  if (detectedNotesList.value.length > 0) {
    detectedNotesList.value = detectedNotesList.value
      .filter((n) => (n.startTime + (n.duration || 0)) > startS && n.startTime < endS)
      .map((n) => ({
        ...n,
        startTime: Math.max(0, Number((n.startTime - startS).toFixed(2))),
      }));
  }
  await finalizeRecordingSubmission(wavBlob, 'studio_trimmed_take.wav');
}

function rewindSession() {
  stopTransportClock();
  pauseRecordedAudio();
  if (reviewAudioElement) {
    reviewAudioElement.currentTime = 0;
  }
  sessionSeconds.value = 0;
  currentElapsedSec.value = 0;
  currentBar.value = 1;
  currentBeat.value = 1;
  if (pianoRollScrollRef.value) {
    pianoRollScrollRef.value.scrollLeft = 0;
    syncRulerScroll();
  }
  if (isPlaying.value || isRecording.value) {
    startTransportClock();
    if (!isRecording.value && recordedAudioUrl.value) {
      playRecordedAudio();
    }
  }
}

function togglePlay() {
  isPlaying.value = !isPlaying.value;
  if (isPlaying.value) {
    startTransportClock();
    if (!isRecording.value && recordedAudioUrl.value) {
      playRecordedAudio();
    }
  } else {
    if (!isRecording.value) {
      stopTransportClock();
      pauseRecordedAudio();
    }
  }
}

async function toggleRecord() {
  if (!isRecording.value) {
    if (isFreeQuotaExhausted.value) {
      quotaError.value = 'Batas Free Trial (3x rekaman & simpan) telah habis. Silakan tingkatkan ke Pro Studio untuk melanjutkan rekaman vokal dan evaluasi tanpa batas.';
      return;
    }
    pauseRecordedAudio();
    // Start Recording
    isRecording.value = true;
    isPlaying.value = true;
    detectedNotesList.value = [];
    activeNoteBlock = null;
    savedReportId.value = null;
    quotaError.value = null;
    sessionScoreDisplay.value = '--';
    pitchTraceBuffer = [];
    livePitchHzWindow = [];
    liveRmsAmpWindow = [];
    lastPitchFrameTs = 0;
    droppedAudioFrames.value = 0;
    clippingEventsCount.value = 0;
    consecutiveSilenceFrames = 0;
    stabilityScore.value = null;
    jitterCents.value = null;
    vibratoRateHz.value = null;
    vibratoExtentCents.value = null;
    activePitchSamples.value = 0;
    drawPitchStabilityScope();
    recordedAudioChunks = [];
    if (recordedAudioUrl.value) {
      URL.revokeObjectURL(recordedAudioUrl.value);
      recordedAudioUrl.value = null;
    }
    lastRecordedAudioBlob.value = null;
    sessionSeconds.value = 0;
    currentElapsedSec.value = 0;
    totalBarsCount.value = 8;
    currentBar.value = 1;
    currentBeat.value = 1;

    if (pianoRollScrollRef.value) {
      pianoRollScrollRef.value.scrollLeft = 0;
      syncRulerScroll();
    }

    startTransportClock();
    await initMicrophoneAndRecorder();
  } else {
    // Stop Recording & Enter Review Scrubber (Screen_Studio_04_Review_Scrubber)
    isRecording.value = false;
    isPlaying.value = false;
    stopTransportClock();

    // Finalize open active note block
    if (activeNoteBlock) {
      activeNoteBlock.duration = Math.max(0.1, currentElapsedSec.value - activeNoteBlock.startTime);
      activeNoteBlock.w = (activeNoteBlock.duration / (totalBarsCount.value * 3.0)) * 100;
      activeNoteBlock = null;
    }

    if (mediaRecorder && mediaRecorder.state !== 'inactive') {
      mediaRecorder.stop();
    }
  }
}

function toggleMetronome() {
  isMetronomeActive.value = !isMetronomeActive.value;
}

function startTransportClock() {
  stopTransportClock();
  transportStartTime = performance.now() - (sessionSeconds.value * 1000);
  transportAnimId = requestAnimationFrame(updateTransportLoop);
}

function stopTransportClock() {
  if (transportAnimId) {
    cancelAnimationFrame(transportAnimId);
    transportAnimId = null;
  }
  if (transportTimer) {
    clearInterval(transportTimer);
    transportTimer = null;
  }
}

// -------------------------------------------------------------
// Real Microphone + MediaRecorder + WebAudio DSP Engine
// -------------------------------------------------------------
async function initMicrophoneAndRecorder() {
  try {
    if (!audioContext || audioContext.state === 'closed') {
      audioContext = new (window.AudioContext || window.webkitAudioContext)();
    }
    if (audioContext.state === 'suspended') {
      await audioContext.resume();
    }

    if (micStream) {
      micStream.getTracks().forEach((t) => t.stop());
      micStream = null;
    }

    const constraints = {
      audio: selectedAudioDeviceId.value
        ? { deviceId: { exact: selectedAudioDeviceId.value }, echoCancellation: false, noiseSuppression: false, autoGainControl: false }
        : { echoCancellation: false, noiseSuppression: false, autoGainControl: false }
    };

    micStream = await navigator.mediaDevices.getUserMedia(constraints);
    micDisconnected.value = false;

    // Refresh devices now that mic access is given
    await refreshAudioDevices();

    const activeTrack = micStream.getAudioTracks()[0];
    if (activeTrack && activeTrack.label) {
      activeMicDeviceLabel.value = activeTrack.label;
    }

    activeSampleRateKhz.value = Math.round((audioContext.sampleRate || 48000) / 1000);

    // Connect DSP Analyser through real GainNode (supports clipping trim)
    const source = audioContext.createMediaStreamSource(micStream);
    inputGainNode = audioContext.createGain();
    inputGainNode.gain.value = clippingTrimApplied.value ? 0.5 : 1.0;
    analyserNode = audioContext.createAnalyser();
    analyserNode.fftSize = 2048;
    analyserNode.smoothingTimeConstant = 0.2;
    source.connect(inputGainNode);
    inputGainNode.connect(analyserNode);

    activeBufferSize.value = analyserNode.fftSize;
    const baseLat = (audioContext.baseLatency || 0.005) * 1000;
    const bufLat = (analyserNode.fftSize / (audioContext.sampleRate || 48000)) * 1000;
    activeLatencyMs.value = Number((baseLat + bufLat).toFixed(1));

    // Initialize Real MediaRecorder
    try {
      recordedAudioChunks = [];
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : (MediaRecorder.isTypeSupported('audio/ogg;codecs=opus') ? 'audio/ogg;codecs=opus' : 'audio/webm');

      mediaRecorder = new MediaRecorder(micStream, { mimeType });
      mediaRecorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          recordedAudioChunks.push(event.data);
        }
      };
      mediaRecorder.onstop = () => {
        if (recordedAudioChunks.length > 0) {
          const mimeType = mediaRecorder.mimeType || 'audio/webm';
          const audioBlob = new Blob(recordedAudioChunks, { type: mimeType });
          lastRecordedAudioBlob.value = audioBlob;
          uploadedFileName.value = '';
          if (recordedAudioUrl.value) {
            URL.revokeObjectURL(recordedAudioUrl.value);
          }
          recordedAudioUrl.value = URL.createObjectURL(audioBlob);
          prepareTrimmerFromBlob(audioBlob);
          try {
            window.__VS_LAST_RECORDED_AUDIO_BLOB__ = audioBlob;
            window.__VS_LAST_AUDIO_URL__ = recordedAudioUrl.value;
            sessionStorage.setItem('vs_last_audio_url', recordedAudioUrl.value);
            saveAudioTake('latest', audioBlob);
          } catch (e) {}
        }
      };
      mediaRecorder.start(250); // Slice every 250ms
    } catch (recorderErr) {
      console.warn('[VocalSense] MediaRecorder fallback:', recorderErr);
    }

    processPitchFrame();
  } catch (err) {
    console.error('[VocalSense DSP] Hardware microphone access error:', err);
    micDisconnected.value = true;
    isRecording.value = false;
    showMicPermissionModal.value = true;
  }
}

watch(clippingTrimApplied, (applied) => {
  if (inputGainNode && audioContext) {
    inputGainNode.gain.setValueAtTime(applied ? 0.5 : 1.0, audioContext.currentTime);
  }
});

// -------------------------------------------------------------
// Screen_Report_01_Processing Animation & Submission to DSP
// -------------------------------------------------------------
async function finalizeRecordingSubmission(audioBlob, filename = 'studio_session_take.webm') {
  isAnalyzing.value = true;
  quotaError.value = null;
  analysisErrorBanner.value = null;
  showProcessingModal.value = true;
  processingPercent.value = 18;
  processingStep.value = 1;

  // Honest guest mode: compute local metrics without fabricating fake cloud report
  if (!isLoggedIn.value) {
    try {
      const totalBlocks = detectedNotesList.value.length;
      const inTuneCount = detectedNotesList.value.filter((b) => Math.abs(b.cents || 0) <= 20).length;
      const acc = totalBlocks > 0 ? Math.round((inTuneCount / totalBlocks) * 1000) / 10 : 0.0;
      const stab = stabilityScore.value !== null ? Number(stabilityScore.value) : 0.0;
      const avgCents = totalBlocks > 0
        ? Math.round((detectedNotesList.value.reduce((s, n) => s + Math.abs(n.cents || 0), 0) / totalBlocks) * 10) / 10
        : 0.0;

      sessionScoreDisplay.value = `${acc.toFixed(1)}% (${acc >= 90 ? 'A' : (acc >= 80 ? 'B' : 'C')})`;
      pendingTakePayload.value = {
        song_title: activeDrill.value?.title || selectedDrill.value?.title || defaultTakeTitle.value,
        overall_score: Math.round((acc * 0.6 + stab * 0.4) * 10) / 10,
        pitch_accuracy: acc,
        stability: stab,
        vibrato: 0.0,
        resonance: 0.0,
        breath_support: 0.0,
        duration_seconds: Math.max(1, sessionSeconds.value),
        sample_rate: audioContext?.sampleRate || 44100,
        avg_pitch_cents: avgCents,
        notes_detected: detectedNotesList.value.map((n) => n.note).slice(0, 12).join(', '),
        anomalies: JSON.stringify([]),
        piano_roll_data: JSON.stringify(detectedNotesList.value),
        recommendations: JSON.stringify([]),
        acoustic_meta: JSON.stringify({ voiced_detected: totalBlocks > 0, avg_pitch_cents: avgCents }),
      };
      if (audioBlob) {
        await saveAudioTake('latest', audioBlob);
      }
      processingPercent.value = 100;
      processingStep.value = 4;
      showLoginToSaveModal.value = true;
    } finally {
      isAnalyzing.value = false;
      showProcessingModal.value = false;
    }
    return;
  }

  try {
    const formData = new FormData();
    if (audioBlob) {
      formData.append('file', audioBlob, filename);
      try {
        window.__VS_LAST_RECORDED_AUDIO_BLOB__ = audioBlob;
        if (!window.__VS_LAST_AUDIO_URL__) {
          window.__VS_LAST_AUDIO_URL__ = URL.createObjectURL(audioBlob);
        }
        sessionStorage.setItem('vs_last_audio_url', window.__VS_LAST_AUDIO_URL__);
      } catch (e) {}
    }
    formData.append('song_title', activeDrill.value?.title || selectedDrill.value?.title || defaultTakeTitle.value);
    formData.append('duration_seconds', Math.max(1, sessionSeconds.value).toString());
    if (detectedNotesList.value.length > 0) {
      formData.append('notes_json', JSON.stringify(detectedNotesList.value));
    }

    processingPercent.value = 46;
    processingStep.value = 2;

    // Call Real FastAPI Server-Side DSP Engine
    const analysis = await api.analyzeSinging(formData);

    processingPercent.value = 78;
    processingStep.value = 3;

    const metrics = analysis.metrics || {};
    const accuracy = Number(metrics.pitch_accuracy ?? 0);
    const overall = Number(metrics.overall_score ?? 0);
    const stabilityVal = Number(metrics.stability ?? 0);
    const grade = overall >= 90 ? 'A' : (overall >= 80 ? 'B' : (overall >= 70 ? 'C' : 'D'));

    sessionScoreDisplay.value = `${overall.toFixed(1)}% (${grade})`;
    stabilityScore.value = Math.round(stabilityVal);

    if (analysis.voiced_detected === false) {
      analysisErrorBanner.value = 'Vokal bernyanyi tidak terdeteksi dengan jelas. Harap bernyanyi lebih dekat ke mikrofon di ruangan hening.';
    }

    const pianoRollFinal = Array.isArray(analysis.piano_roll) ? analysis.piano_roll : detectedNotesList.value;
    const anomaliesList = Array.isArray(analysis.anomalies) ? analysis.anomalies : [];
    const recommendationsList = Array.isArray(analysis.recommendations) ? analysis.recommendations : [];
    const realDuration = Number(analysis.duration_seconds ?? Math.max(1, sessionSeconds.value));

    const reportPayload = {
      song_title: activeDrill.value?.title || selectedDrill.value?.title || defaultTakeTitle.value,
      overall_score: overall,
      pitch_accuracy: accuracy,
      stability: stabilityVal,
      vibrato: Number(metrics.vibrato ?? 0),
      resonance: Number(metrics.resonance ?? 0),
      breath_support: Number(metrics.breath_support ?? 0),
      duration_seconds: realDuration,
      sample_rate: Number(analysis.sample_rate ?? audioContext?.sampleRate ?? 44100),
      avg_pitch_cents: Number(analysis.avg_pitch_cents ?? analysis.acoustic_meta?.avg_pitch_cents ?? 0),
      notes_detected: analysis.notes_detected ?? pianoRollFinal.map((n) => n.note).slice(0, 16).join(', '),
      anomalies: JSON.stringify(anomaliesList),
      piano_roll_data: JSON.stringify(pianoRollFinal),
      recommendations: JSON.stringify(recommendationsList),
      acoustic_meta: JSON.stringify(analysis.acoustic_meta ?? {}),
      audio_url: analysis.audio_url || null,
    };

    const repRes = await api.createReport(reportPayload);
    savedReportId.value = repRes.id;
    reportPayload.id = repRes.id;
    window.__VS_LAST_REPORT_ID__ = repRes.id;
    if (audioBlob) {
      await saveAudioTake(repRes.id, audioBlob);
      await saveAudioTake('latest', audioBlob);
    }
    localStorage.setItem('vs_last_report', JSON.stringify(reportPayload));
    await fetchReportsHistory();

    processingPercent.value = 100;
    processingStep.value = 4;

    router.push(`/report?session_id=${repRes.id}`);
  } catch (err) {
    console.error('[VocalSense] Analysis / save failed:', err);
    quotaError.value = err?.message || 'Gagal menganalisis atau menyimpan sesi vokal ke server.';
  } finally {
    isAnalyzing.value = false;
    showProcessingModal.value = false;
    currentFreq.value = 0.0;
    currentNote.value = '--';
    currentCents.value = 0;
    activeVocalRegister.value = 'Siaga';
    signalDbfs.value = '-60.0';
    signalPercent.value = 4;
  }
}

async function fetchReportsHistory() {
  if (!isLoggedIn.value) return;
  try {
    const list = await api.getReports();
    if (Array.isArray(list)) {
      savedReportsList.value = list;
    }
  } catch {}
}

// -------------------------------------------------------------
// Real-Time Pitch Tracking (60 FPS WebAudio DSP with Noise Gate)
// -------------------------------------------------------------
let lastMidiTracked = null;
let silenceFrameCount = 0;
let pendingNoteBuffer = null;
let pendingNoteFrames = 0;
let pendingNoteStartSec = 0;
let activeNoteBlock = null;

function processPitchFrame() {
  if (!isRecording.value || !analyserNode) return;

  if (isMuted.value) {
    signalDbfs.value = '-60.0';
    signalPercent.value = 4;
    pcmLevels.value = [...pcmLevels.value.slice(1), 0.02];
    handleSilence(performance.now());
    requestAnimationFrame(processPitchFrame);
    return;
  }

  const buffer = new Float32Array(analyserNode.fftSize);
  analyserNode.getFloatTimeDomainData(buffer);

  // Calculate RMS, Peak & dBFS
  let sumSq = 0;
  let peakAmp = 0;
  for (let i = 0; i < buffer.length; i++) {
    const absVal = Math.abs(buffer[i]);
    if (absVal > peakAmp) peakAmp = absVal;
    sumSq += buffer[i] * buffer[i];
  }
  const rms = Math.sqrt(sumSq / buffer.length);
  const dbfs = rms > 0.00001 ? Math.max(-60, 20 * Math.log10(rms)) : -60;
  signalDbfs.value = dbfs.toFixed(1);
  signalPercent.value = Math.max(8, Math.min(100, ((dbfs + 60) / 60) * 100));

  // Real live waveform scrolling level
  const visualLevel = Math.max(0.03, Math.min(1.0, rms * 4.5));
  pcmLevels.value = [...pcmLevels.value.slice(1), visualLevel];

    // Real digital clipping & frame-jank detection (>= 0.995 full scale across >= 8 frames)
  const frameNow = performance.now();
  if (lastPitchFrameTs > 0 && frameNow - lastPitchFrameTs > 50) {
    droppedAudioFrames.value += Math.max(1, Math.floor((frameNow - lastPitchFrameTs) / 16.7) - 1);
  }
  lastPitchFrameTs = frameNow;

  if (peakAmp >= 0.995) {
    consecutiveClipFrames++;
    clippingEventsCount.value++;
    const peakDb = 20 * Math.log10(peakAmp);
    clipPeakDbfs.value = Number(peakDb.toFixed(1));
    if (consecutiveClipFrames >= 8 && !showClippingModal.value) {
      showClippingModal.value = true;
      consecutiveClipFrames = 0;
    }
  } else {
    consecutiveClipFrames = 0;
  }

  // Noise Gate check: Hanya proses jika sinyal vokal berada di atas ambang batas (default -40 dBFS)
  const isAboveGate = dbfs >= micNoiseGateDbfs.value && rms >= 0.004;

  const now = frameNow;

  if (isAboveGate) {
    // Ambil pitch dengan ambang kejelasan harmonik 0.52 agar vokal bernapas/lembut tidak putus-putus
    const pitch = detectPitch(buffer, audioContext.sampleRate, 0.52);
    if (pitch >= 75 && pitch <= 1150) {
      silenceFrameCount = 0;
      consecutiveSilenceFrames = 0;
      currentFreq.value = pitch;

      // Update live clinical jitter & shimmer windows for vocal safety monitor
      livePitchHzWindow.push(pitch);
      if (livePitchHzWindow.length > 90) livePitchHzWindow.shift();
      liveRmsAmpWindow.push(rms);
      if (liveRmsAmpWindow.length > 90) liveRmsAmpWindow.shift();
      if (livePitchHzWindow.length >= 10) {
        fatigueJitterPct.value = computeJitter(livePitchHzWindow);
      }
      if (liveRmsAmpWindow.length >= 10) {
        let diffSum = 0;
        let ampSum = 0;
        for (let i = 0; i < liveRmsAmpWindow.length; i++) {
          ampSum += liveRmsAmpWindow[i];
          if (i > 0) diffSum += Math.abs(liveRmsAmpWindow[i] - liveRmsAmpWindow[i - 1]);
        }
        const meanAmp = ampSum / liveRmsAmpWindow.length;
        if (meanAmp > 0) {
          fatigueShimmerPct.value = Number((((diffSum / (liveRmsAmpWindow.length - 1)) / meanAmp) * 100).toFixed(2));
        }
      }
      totalCumulativeSingingSec.value = Math.max(totalCumulativeSingingSec.value, sessionSeconds.value);

      // Gunakan hysteresis intonasi (±0.60 semitone) untuk meredam jitter vibrato alami
      const noteInfo = freqToNote(pitch, 440, lastMidiTracked);
      if (noteInfo) {
        lastMidiTracked = noteInfo.midiNote;
        const fullNoteName = `${noteInfo.note}${noteInfo.octave}`;
        currentNote.value = fullNoteName;
        currentCents.value = noteInfo.cents;

        // Sub-cent floating-point deviation for acoustic oscilloscope & LFO vibrato analysis
        const exactMidi = 69 + 12 * Math.log2(pitch / 440);
        const centsFromTarget = Math.max(-60, Math.min(60, (exactMidi - noteInfo.midiNote) * 100));
        pitchTraceBuffer.push({
          t: now,
          exactMidi,
          centsFromTarget,
          voiced: true,
        });
        if (pitchTraceBuffer.length > TRACE_CAPACITY) {
          pitchTraceBuffer.shift();
        }
        updateStabilityAndVibratoMetrics(now);
        drawPitchStabilityScope();

        // Register suara untuk telemetri di panel kanan
        if (pitch < 261.63) {
          activeVocalRegister.value = 'Chest Voice';
        } else if (pitch < 392.00) {
          activeVocalRegister.value = 'Mixed Voice';
        } else {
          activeVocalRegister.value = 'Head Voice';
        }

        // Ekspansi rentang dinamis jika dalam mode adaptif
        ensureMidiInRange(noteInfo.midiNote);

        const currentSec = currentElapsedSec.value;

        // Jika suara vokal terus berlanjut pada nada yang sama, pertahankan balok aktif (reactive proxy)
        if (activeNoteBlock && activeNoteBlock.midiNote === noteInfo.midiNote) {
          activeNoteBlock.duration = Math.max(0.08, currentSec - activeNoteBlock.startTime);
          activeNoteBlock.cents = noteInfo.cents;
          activeNoteBlock.w = (activeNoteBlock.duration / (totalBarsCount.value * 3.0)) * 100;
          pendingNoteBuffer = null;
          pendingNoteFrames = 0;
        } else {
          // Cek apakah balok terakhir bernada sama dan baru saja jeda singkat (<= 0.28s) -> sambung ulang agar mulus
          const lastBlock = detectedNotesList.value[detectedNotesList.value.length - 1];
          const lastEnd = lastBlock ? (lastBlock.startTime + lastBlock.duration) : -1;
          if (!activeNoteBlock && lastBlock && lastBlock.midiNote === noteInfo.midiNote && (currentSec - lastEnd) <= 0.28) {
            activeNoteBlock = lastBlock;
            activeNoteBlock.duration = Math.max(0.08, currentSec - activeNoteBlock.startTime);
            activeNoteBlock.cents = noteInfo.cents;
            activeNoteBlock.w = (activeNoteBlock.duration / (totalBarsCount.value * 3.0)) * 100;
            pendingNoteBuffer = null;
            pendingNoteFrames = 0;
          } else if (pendingNoteBuffer === noteInfo.midiNote) {
            // Debounce 3 frame (~50ms): responsif tapi tetap menyaring glitch 1-2 frame
            pendingNoteFrames++;
            if (pendingNoteFrames >= 3) {
              let prevEndTime = 0;
              if (activeNoteBlock) {
                activeNoteBlock.duration = Math.max(0.08, pendingNoteStartSec - activeNoteBlock.startTime);
                activeNoteBlock.w = (activeNoteBlock.duration / (totalBarsCount.value * 3.0)) * 100;
                // Buang balok micro-glitch (< 0.08s) agar tidak menumpuk di piano roll
                if (activeNoteBlock.duration < 0.08 && detectedNotesList.value[detectedNotesList.value.length - 1] === activeNoteBlock) {
                  detectedNotesList.value.pop();
                } else {
                  prevEndTime = activeNoteBlock.startTime + activeNoteBlock.duration;
                }
              }
              const nextStart = Math.max(prevEndTime, pendingNoteStartSec);
              const initDur = Math.max(0.08, currentSec - nextStart);
              detectedNotesList.value.push({
                startTime: nextStart,
                duration: initDur,
                midiNote: noteInfo.midiNote,
                note: fullNoteName,
                cents: noteInfo.cents,
                x: (nextStart / (totalBarsCount.value * 3.0)) * 100,
                w: (initDur / (totalBarsCount.value * 3.0)) * 100
              });
              // Ambil referensi reactive proxy dari array agar update durasi live langsung me-render mulus di Vue
              activeNoteBlock = detectedNotesList.value[detectedNotesList.value.length - 1];

              pendingNoteBuffer = null;
              pendingNoteFrames = 0;
            }
          } else {
            pendingNoteBuffer = noteInfo.midiNote;
            pendingNoteFrames = 1;
            pendingNoteStartSec = currentSec;
          }
        }
      }
    } else {
      handleSilence(now);
    }
  } else {
    handleSilence(now);
  }

  requestAnimationFrame(processPitchFrame);
}

function handleSilence(now = performance.now()) {
  silenceFrameCount++;
  // Jangan langsung hapus pendingNote saat dropout 1-2 frame agar blok nada tidak nyendat-nyendat
  if (silenceFrameCount >= 3) {
    pendingNoteBuffer = null;
    pendingNoteFrames = 0;
  }

  if (consecutiveSilenceFrames < 2) {
    consecutiveSilenceFrames++;
    pitchTraceBuffer.push({
      t: now,
      exactMidi: null,
      centsFromTarget: null,
      voiced: false,
    });
    if (pitchTraceBuffer.length > TRACE_CAPACITY) {
      pitchTraceBuffer.shift();
    }
    drawPitchStabilityScope();
  }

  // Toleransi hening 12 frame (~200ms) agar konsonan atau micro-dropout tidak memotong nada sustain
  if (silenceFrameCount >= 12) {
    if (activeNoteBlock) {
      activeNoteBlock.duration = Math.max(0.08, currentElapsedSec.value - activeNoteBlock.startTime);
      activeNoteBlock.w = (activeNoteBlock.duration / (totalBarsCount.value * 3.0)) * 100;
      if (activeNoteBlock.duration < 0.08 && detectedNotesList.value[detectedNotesList.value.length - 1] === activeNoteBlock) {
        detectedNotesList.value.pop();
      }
      activeNoteBlock = null;
    }
  }

  if (silenceFrameCount > 6) {
    lastMidiTracked = null;
    currentFreq.value = 0.0;
    currentNote.value = '--';
    currentCents.value = 0;
    activeVocalRegister.value = 'Siaga';
  }
}

// -------------------------------------------------------------
// Real-time Pitch-Cents Deviation & Vibrato LFO Telemetry
// -------------------------------------------------------------
function updateStabilityAndVibratoMetrics(now) {
  const windowCutoff = now - 1800;
  const voicedFrames = pitchTraceBuffer.filter((f) => f.voiced && f.t >= windowCutoff);
  activePitchSamples.value = voicedFrames.length;

  if (voicedFrames.length < 8) {
    return;
  }

  // Moving-mean baseline (5-frame window) separates slow pitch glides from LFO vibrato & jitter
  const detrendedCents = [];
  let sumSqDev = 0;
  for (let i = 0; i < voicedFrames.length; i++) {
    const start = Math.max(0, i - 2);
    const end = Math.min(voicedFrames.length - 1, i + 2);
    let meanMidi = 0;
    for (let j = start; j <= end; j++) {
      meanMidi += voicedFrames[j].exactMidi;
    }
    meanMidi /= end - start + 1;

    const residualCents = (voicedFrames[i].exactMidi - meanMidi) * 100;
    detrendedCents.push(residualCents);
    sumSqDev += voicedFrames[i].centsFromTarget * voicedFrames[i].centsFromTarget;
  }

  // Frame-to-frame micro-jitter in cents
  let jitterSum = 0;
  for (let i = 1; i < voicedFrames.length; i++) {
    jitterSum += Math.abs(voicedFrames[i].centsFromTarget - voicedFrames[i - 1].centsFromTarget);
  }
  const jitter = jitterSum / (voicedFrames.length - 1);
  const rmsDev = Math.sqrt(sumSqDev / voicedFrames.length);

  jitterCents.value = jitter;
  stabilityScore.value = Math.max(0, Math.min(100, Math.round(100 - rmsDev * 1.15 - jitter * 1.4)));

  // Zero-crossings of detrended residual to detect periodic vocal vibrato (3.8–8.5 Hz)
  const minVal = Math.min(...detrendedCents);
  const maxVal = Math.max(...detrendedCents);
  const peakSwing = maxVal - minVal;

  let resVarSum = 0;
  for (let i = 0; i < detrendedCents.length; i++) {
    resVarSum += detrendedCents[i] * detrendedCents[i];
  }
  const stdResidual = Math.sqrt(resVarSum / detrendedCents.length);

  const crossings = [];
  for (let i = 1; i < detrendedCents.length; i++) {
    const prev = detrendedCents[i - 1];
    const curr = detrendedCents[i];
    if ((prev < 0 && curr >= 0) || (prev > 0 && curr <= 0)) {
      crossings.push(voicedFrames[i].t);
    }
  }

  if (crossings.length >= 4 && peakSwing >= 14) {
    const spanSec = (crossings[crossings.length - 1] - crossings[0]) / 1000;
    const halfCycles = crossings.length - 1;
    const rateHz = spanSec > 0 ? halfCycles / (2 * spanSec) : 0;
    if (rateHz >= 3.8 && rateHz <= 8.5) {
      vibratoRateHz.value = rateHz;
      vibratoExtentCents.value = Math.min(60, 1.414 * stdResidual);
      return;
    }
  }

  vibratoRateHz.value = null;
  vibratoExtentCents.value = Math.min(60, peakSwing / 2);
}

function drawPitchStabilityScope() {
  const canvas = vibratoCanvasRef.value;
  if (!canvas) return;

  const rect = canvas.getBoundingClientRect();
  const cssW = Math.max(240, Math.floor(rect.width || 354));
  const cssH = Math.max(56, Math.floor(rect.height || 64));
  const dpr = window.devicePixelRatio || 1;

  if (canvas.width !== Math.round(cssW * dpr) || canvas.height !== Math.round(cssH * dpr)) {
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
  }

  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, cssW, cssH);

  const padTop = 7;
  const padBottom = 7;
  const plotH = cssH - padTop - padBottom;
  const centsToY = (c) => {
    const clamped = Math.max(-55, Math.min(55, c));
    return padTop + ((55 - clamped) / 110) * plotH;
  };

  const yPlus50 = centsToY(50);
  const yPlus20 = centsToY(20);
  const yZero = centsToY(0);
  const yMinus20 = centsToY(-20);
  const yMinus50 = centsToY(-50);

  // Shaded conservatory ±20c tolerance band
  ctx.fillStyle = 'rgba(213, 255, 64, 0.05)';
  ctx.fillRect(0, yPlus20, cssW, yMinus20 - yPlus20);

  // ±50c dashed outer reticle
  ctx.strokeStyle = '#1E1E1B';
  ctx.lineWidth = 1;
  ctx.setLineDash([3, 3]);
  ctx.beginPath();
  ctx.moveTo(0, yPlus50);
  ctx.lineTo(cssW, yPlus50);
  ctx.moveTo(0, yMinus50);
  ctx.lineTo(cssW, yMinus50);
  ctx.stroke();

  // ±20c tolerance borders
  ctx.strokeStyle = 'rgba(213, 255, 64, 0.18)';
  ctx.setLineDash([2, 3]);
  ctx.beginPath();
  ctx.moveTo(0, yPlus20);
  ctx.lineTo(cssW, yPlus20);
  ctx.moveTo(0, yMinus20);
  ctx.lineTo(cssW, yMinus20);
  ctx.stroke();

  // 0c center reference baseline
  ctx.setLineDash([]);
  ctx.strokeStyle = 'rgba(213, 255, 64, 0.32)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(0, yZero);
  ctx.lineTo(cssW, yZero);
  ctx.stroke();

  // Calibrated left-edge micro scale labels
  ctx.font = '600 9px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace';
  ctx.fillStyle = '#52525B';
  ctx.textAlign = 'left';
  ctx.textBaseline = 'middle';
  ctx.fillText('+50c', 5, yPlus50 + 2);
  ctx.fillText('0c', 5, yZero);
  ctx.fillText('-50c', 5, yMinus50 - 2);

  const hasVoicedSamples = pitchTraceBuffer.some((f) => f.voiced);
  if (!hasVoicedSamples) {
    ctx.font = '600 9px Poppins, sans-serif';
    ctx.fillStyle = '#3F3F46';
    ctx.textAlign = 'right';
    ctx.textBaseline = 'middle';
    ctx.fillText('Menunggu nada vokal...', cssW - 8, yZero - 7);
    return;
  }

  // Real sub-cent F0 deviation trace (breaks cleanly across silence gaps)
  const plotLeft = 30;
  const plotW = Math.max(40, cssW - plotLeft - 8);
  const startIndex = Math.max(0, pitchTraceBuffer.length - TRACE_CAPACITY);
  const count = pitchTraceBuffer.length - startIndex;

  let lastVoicedPt = null;
  for (let i = 1; i < count; i++) {
    const prev = pitchTraceBuffer[startIndex + i - 1];
    const curr = pitchTraceBuffer[startIndex + i];
    if (!prev.voiced || !curr.voiced) continue;

    const x1 = plotLeft + ((i - 1) / Math.max(1, TRACE_CAPACITY - 1)) * plotW;
    const y1 = centsToY(prev.centsFromTarget);
    const x2 = plotLeft + (i / Math.max(1, TRACE_CAPACITY - 1)) * plotW;
    const y2 = centsToY(curr.centsFromTarget);

    const absCents = Math.abs(curr.centsFromTarget);
    ctx.strokeStyle = absCents <= 20 ? '#D5FF40' : absCents <= 35 ? '#F59E0B' : '#EF4444';
    ctx.lineWidth = 1.8;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();

    lastVoicedPt = { x: x2, y: y2, color: ctx.strokeStyle };
  }

  if (lastVoicedPt) {
    ctx.fillStyle = lastVoicedPt.color;
    ctx.beginPath();
    ctx.arc(lastVoicedPt.x, lastVoicedPt.y, 2.8, 0, Math.PI * 2);
    ctx.fill();
  }
}

// -------------------------------------------------------------
// Save & Authentication Handlers
// -------------------------------------------------------------
function handleSaveAndExit() {
  if (isRecording.value) {
    toggleRecord();
  }
  if (!isLoggedIn.value) {
    if (detectedNotesList.value.length > 0 || sessionSeconds.value > 2) {
      if (!pendingTakePayload.value) {
        const totalBlocks = detectedNotesList.value.length;
        const inTuneCount = detectedNotesList.value.filter((b) => Math.abs(b.cents || 0) <= 20).length;
        const acc = totalBlocks > 0 ? Math.round((inTuneCount / totalBlocks) * 1000) / 10 : 0.0;
        const stab = stabilityScore.value !== null ? Number(stabilityScore.value) : 0.0;
        pendingTakePayload.value = {
          song_title: activeDrill.value?.title || selectedDrill.value?.title || 'Sesi Vokal Studio',
          overall_score: Math.round((acc * 0.6 + stab * 0.4) * 10) / 10,
          pitch_accuracy: acc,
          stability: stab,
          vibrato: 0.0,
          resonance: 0.0,
          breath_support: 0.0,
          duration_seconds: Math.max(1, sessionSeconds.value),
          sample_rate: audioContext?.sampleRate || 44100,
          avg_pitch_cents: 0.0,
          notes_detected: detectedNotesList.value.map((n) => n.note).slice(0, 12).join(', '),
          anomalies: JSON.stringify([]),
          piano_roll_data: JSON.stringify(detectedNotesList.value),
          recommendations: JSON.stringify([]),
        };
      }
      showLoginToSaveModal.value = true;
      return;
    }
  }
  router.push('/');
}

function goToLoginToSave() {
  if (pendingTakePayload.value) {
    localStorage.setItem('vs_pending_take', JSON.stringify(pendingTakePayload.value));
  }
  showLoginToSaveModal.value = false;
  router.push({ path: '/login', query: { redirect: '/studio', save_pending: '1' } });
}

// -------------------------------------------------------------
// Lifecycle
// -------------------------------------------------------------
watch(
  () => route.query.catalog,
  (val) => {
    if (val === '1') {
      openSolfeggioCatalog();
      const nextQuery = { ...route.query };
      delete nextQuery.catalog;
      router.replace({ query: nextQuery });
    }
  }
);

onMounted(async () => {
  window.addEventListener('keydown', handleStudioKeydown);
  updateBarWidth();
  window.addEventListener('resize', updateBarWidth);
  drawPitchStabilityScope();
  if (typeof ResizeObserver !== 'undefined' && vibratoCanvasRef.value) {
    vibratoResizeObserver = new ResizeObserver(() => drawPitchStabilityScope());
    vibratoResizeObserver.observe(vibratoCanvasRef.value);
  }
  syncAuthSession();
  await refreshAudioDevices();
  window.addEventListener('auth-change', syncAuthSession);
  window.addEventListener('storage', syncAuthSession);
  await checkAuthSession();
  fetchReportsHistory();
  await hydrateDrillCatalog();

  if (route.query.catalog === '1') {
    openSolfeggioCatalog();
    const nextQuery = { ...route.query };
    delete nextQuery.catalog;
    router.replace({ query: nextQuery });
  }

  const qDrillId = route.query.drill ? String(route.query.drill) : '';
  if (qDrillId) {
    const matchedDrill = drillModules.value.find(d => d.id === qDrillId);
    if (matchedDrill) {
      if (route.query.autostart === '1') {
        studioMode.value = 'daw';
        startDrill(matchedDrill);
      } else {
        selectedDrill.value = matchedDrill;
      }
    }
  }

  // If user just logged in with a pending take from guest mode:
  const pending = localStorage.getItem('vs_pending_take');
  if (pending && isLoggedIn.value) {
    try {
      const payload = JSON.parse(pending);
      localStorage.removeItem('vs_pending_take');
      const repRes = await api.createReport(payload);
      savedReportId.value = repRes.id;
      await fetchReportsHistory();
      // Directly open the newly created private report!
      router.push(`/report?session_id=${repRes.id}`);
    } catch (e) {
      console.warn('[VocalSense] Auto-save pending take failed:', e);
    }
  }
});

onUnmounted(() => {
  window.removeEventListener('keydown', handleStudioKeydown);
  clearDrillTimers();
  pauseRecordedAudio();
  window.removeEventListener('resize', updateBarWidth);
  window.removeEventListener('auth-change', syncAuthSession);
  window.removeEventListener('storage', syncAuthSession);
  if (vibratoResizeObserver) {
    vibratoResizeObserver.disconnect();
    vibratoResizeObserver = null;
  }
  if (fatigueRestTimer) {
    clearInterval(fatigueRestTimer);
    fatigueRestTimer = null;
  }
  stopTransportClock();
  if (micStream) {
    micStream.getTracks().forEach(t => t.stop());
  }
  if (audioContext) {
    audioContext.close();
  }
});
</script>

<style scoped>
/* Scoped overrides matching Jakob DAW specifications */
</style>
