<template>
  <div class="home-view min-h-[100dvh] bg-[#0E0E0D] text-white flex flex-col selection:bg-[#D5FF40] selection:text-[#0E0E0D] overflow-x-clip">
    <Navbar />

    <main class="flex-1 w-full relative">

      <!-- ========================================================
           1. HERO + STUDIO DAW PREVIEW
           ======================================================== -->
      <section class="relative pt-16 pb-24 lg:pt-20 lg:pb-32 overflow-hidden">
        <div class="relative max-w-[1520px] mx-auto px-5 sm:px-8 lg:px-12 flex flex-col items-center text-center">
          <h1 class="text-4xl sm:text-6xl lg:text-[68px] font-semibold tracking-[-0.03em] leading-[1.06] text-white max-w-[920px] mb-6">
            Nada Terukur<br />
            <span class="text-[#D5FF40]">Vokal Lebih Terkontrol</span>
          </h1>

          <p class="text-base sm:text-lg text-[#C4C7BA] max-w-[640px] leading-relaxed mb-8">
            Workstation analisis vokal berbasis DSP YIN v2.4. Rekam suara langsung di browser, pantau deviasi per sen, dan ikuti panduan latihan visual.
          </p>

          <div class="flex flex-wrap items-center justify-center gap-3 mb-12 lg:mb-16">
            <router-link
              to="/studio"
              class="h-12 px-8 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#0E0E0D] font-semibold text-sm sm:text-[15px] flex items-center justify-center transition-[background-color,transform] duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
            >
              Buka Studio
            </router-link>
            <router-link
              to="/tuner"
              class="h-12 px-7 rounded-[8px] bg-[#191917] hover:bg-[#22221F] border border-white/[0.1] hover:border-white/[0.2] text-white font-medium text-sm sm:text-[15px] flex items-center justify-center transition-colors active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
            >
              Coba Tuner
            </router-link>
          </div>

          <!-- Full-Width Studio DAW Stage -->
          <div class="relative w-full">
            <router-link
              to="/studio"
              class="group relative block rounded-[16px] bg-[#141413] border border-white/[0.1] hover:border-white/[0.18] transition-colors overflow-hidden focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
              title="Masuk ke VocalSense Studio"
            >
              <div class="px-5 sm:px-6 py-3 bg-[#191917] border-b border-white/[0.08] flex items-center justify-between text-xs text-[#A1A1AA]">
                <div class="flex items-center gap-3">
                  <img src="/favicon.svg" alt="" class="w-4 h-4 object-contain" aria-hidden="true" />
                  <span class="text-white font-medium">VocalSense Studio DAW</span>
                  <span class="hidden sm:inline text-[#52525B]">/</span>
                  <span class="hidden sm:inline">Piano roll &amp; intonasi real-time</span>
                </div>
                <span class="text-[#D5FF40] group-hover:underline font-medium">Masuk ke Workspace</span>
              </div>

              <div class="bg-[#0E0E0D] overflow-hidden">
                <img
                  src="/studio-preview.png"
                  alt="Antarmuka VocalSense Studio DAW dengan piano roll dan telemetri intonasi"
                  class="w-full h-auto block"
                />
              </div>
            </router-link>
          </div>
        </div>
      </section>

      <!-- ========================================================
           2. WIDE ASYMMETRIC FEATURE SHOWCASE
           ======================================================== -->
      <section class="reveal-section py-20 lg:py-28 border-t border-white/[0.08]">
        <div class="max-w-[1520px] mx-auto px-5 sm:px-8 lg:px-12 flex flex-col gap-10 lg:gap-12">
          <div class="text-center max-w-[760px] mx-auto">
            <h2 class="text-3xl sm:text-4xl lg:text-[44px] font-semibold tracking-[-0.025em] leading-[1.12] text-white mb-4">
              Kenapa Vokalis Memilih VocalSense
            </h2>
            <p class="text-sm sm:text-base text-[#C4C7BA] leading-relaxed">
              Setiap sesi latihan diterjemahkan menjadi metrik akustik nyata yang mudah dibaca dan langsung bisa dilatih ulang.
            </p>
          </div>

          <!-- Row 1: Wide Editorial Featured Panel -->
          <div class="relative rounded-[16px] bg-[#141413] border border-white/[0.08] overflow-hidden grid grid-cols-1 lg:grid-cols-12 items-stretch min-h-[380px]">
            <div class="relative z-10 lg:col-span-5 p-6 sm:p-8 lg:p-12 flex flex-col justify-between gap-6">
              <div class="flex flex-col items-start gap-3">
                <span class="text-xs font-medium text-[#A1A1AA]">YIN v2.4 fast autocorrelation</span>
                <h3 class="text-2xl sm:text-3xl font-semibold text-white tracking-tight leading-tight">
                  Presisi Nada, Bukan Tebakan
                </h3>
                <p class="text-sm sm:text-[15px] text-[#C4C7BA] leading-relaxed">
                  Algoritma NSDF dan interpolasi parabolik membaca frekuensi dasar F0 terhadap standar A4 = 440 Hz dengan jendela toleransi ±20 sen tanpa lompatan oktaf.
                </p>
              </div>

              <div class="flex flex-col gap-5">
                <div class="grid grid-cols-3 gap-4 pt-4 border-t border-white/[0.08] text-xs">
                  <div>
                    <div class="text-[#A1A1AA]">Rentang F0</div>
                    <div class="text-white font-mono tabular-nums font-medium mt-1">75 - 1150 Hz</div>
                  </div>
                  <div>
                    <div class="text-[#A1A1AA]">Noise Gate</div>
                    <div class="text-white font-medium mt-1">Pre-Emphasis</div>
                  </div>
                  <div>
                    <div class="text-[#A1A1AA]">Kalibrasi</div>
                    <div class="text-[#D5FF40] font-medium mt-1">A4 = <span class="font-mono tabular-nums">440</span> Hz</div>
                  </div>
                </div>

                <router-link
                  to="/tuner"
                  class="self-start h-11 px-5 rounded-[8px] bg-[#191917] hover:bg-[#22221F] border border-white/[0.1] hover:border-white/[0.2] text-sm font-medium text-white inline-flex items-center transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
                >
                  Buka Chromatic Tuner
                </router-link>
              </div>
            </div>

            <!-- Right Bleed Macro Hardware Photography -->
            <div class="relative lg:col-span-7 min-h-[260px] lg:min-h-full overflow-hidden">
              <img
                src="/visual-pitch-precision.jpg"
                alt="Meteran tuning audio presisi matte-black dengan jarum kalibrasi lime"
                class="w-full h-full object-cover block"
              />
              <div
                class="pointer-events-none absolute inset-0"
                style="background: linear-gradient(to right, #141413 0%, rgba(20,20,19,0.35) 28%, rgba(20,20,19,0.05) 100%);"
                aria-hidden="true"
              ></div>
            </div>
          </div>

          <!-- Row 2: Two Full-Bleed Editorial Photography Cards -->
          <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 lg:gap-8">
            <!-- Left 6-col: Panduan Latihan Visual -->
            <div class="lg:col-span-6 relative rounded-[16px] bg-[#141413] border border-white/[0.08] overflow-hidden flex flex-col justify-between min-h-[440px]">
              <img
                src="/visual-vocal-practice.jpg"
                alt="Vokalis berlatih di depan mikrofon kondensor dengan headphone monitor studio"
                class="absolute inset-0 w-full h-full object-cover opacity-70"
              />
              <div
                class="absolute inset-0"
                style="background: linear-gradient(to top, #0E0E0D 18%, rgba(14,14,13,0.65) 56%, rgba(14,14,13,0.22) 100%);"
                aria-hidden="true"
              ></div>

              <div class="relative p-6 sm:p-8 flex items-center justify-between text-xs">
                <span class="px-3 py-1 rounded-[6px] bg-[#0E0E0D]/85 border border-white/[0.1] text-[#C4C7BA]">Maestro AI + Live mic</span>
                <span class="font-mono tabular-nums text-[#C4C7BA]">55 - 110 BPM</span>
              </div>

              <div class="relative p-6 sm:p-8 flex flex-col items-start gap-3">
                <h3 class="text-2xl sm:text-[26px] font-semibold text-white tracking-tight">Panduan Latihan Visual</h3>
                <p class="text-sm sm:text-[15px] text-[#C4C7BA] leading-relaxed max-w-[50ch]">
                  Latihan harian tidak lagi berupa teks pasif. Ikuti blok nada Do-Re-Mi interaktif, pacer pernapasan, dan jejak pitch mikrofon secara real-time.
                </p>
                <router-link
                  to="/curriculum"
                  class="mt-1 h-11 px-5 rounded-[8px] bg-[#191917]/90 hover:bg-[#22221F] border border-white/[0.12] hover:border-white/[0.22] text-sm font-medium text-white inline-flex items-center transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
                >
                  Lihat Kurikulum Visual
                </router-link>
              </div>
            </div>

            <!-- Right 6-col: Studio Photography + 3-Band Resonance -->
            <div class="lg:col-span-6 relative rounded-[16px] bg-[#141413] border border-white/[0.08] overflow-hidden flex flex-col justify-between min-h-[440px]">
              <img
                src="/vocal-studio-editorial.jpg"
                alt="Mikrofon kondensor vokal di ruang studio akustik"
                class="absolute inset-0 w-full h-full object-cover opacity-70"
              />
              <div
                class="absolute inset-0"
                style="background: linear-gradient(to top, #0E0E0D 18%, rgba(14,14,13,0.62) 56%, rgba(14,14,13,0.22) 100%);"
                aria-hidden="true"
              ></div>

              <div class="relative p-6 sm:p-8 flex items-center justify-between text-xs">
                <span class="px-3 py-1 rounded-[6px] bg-[#0E0E0D]/85 border border-white/[0.1] text-[#C4C7BA]">Welch PSD 3-band</span>
                <span class="font-mono tabular-nums text-[#C4C7BA]">100 Hz - 3000 Hz</span>
              </div>

              <div class="relative p-6 sm:p-8 flex flex-col gap-3">
                <h3 class="text-2xl sm:text-[26px] font-semibold text-white tracking-tight">Visibilitas Resonansi Nyata</h3>
                <p class="text-sm sm:text-[15px] text-[#C4C7BA] leading-relaxed max-w-[52ch]">
                  Pantau pembagian energi suara pada pita Chest (100-300 Hz), Mask (300-1000 Hz), dan Head Voice (1000-3000 Hz) agar proyeksi tetap jernih tanpa tegangan laring.
                </p>
                <div class="flex flex-wrap gap-2 pt-1 text-xs">
                  <span class="px-3 py-1.5 rounded-[6px] bg-[#141413]/90 border border-white/[0.1] text-[#C4C7BA]">Chest <span class="font-mono tabular-nums">100-300</span> Hz</span>
                  <span class="px-3 py-1.5 rounded-[6px] bg-[#1A2204]/95 border border-[#3E520A] text-[#D5FF40]">Mask <span class="font-mono tabular-nums">300-1k</span> Hz</span>
                  <span class="px-3 py-1.5 rounded-[6px] bg-[#141413]/90 border border-white/[0.1] text-[#C4C7BA]">Head <span class="font-mono tabular-nums">1k-3k</span> Hz</span>
                </div>
              </div>
            </div>
          </div>

          <!-- Row 3: Full-Width DAW Workflow Strip -->
          <div class="relative rounded-[16px] bg-[#141413] border border-white/[0.08] overflow-hidden grid grid-cols-1 lg:grid-cols-12 items-center">
            <div class="relative z-10 lg:col-span-7 p-6 sm:p-10 flex flex-col gap-3">
              <span class="text-xs font-medium text-[#A1A1AA]">Alur terintegrasi</span>
              <h3 class="text-xl sm:text-2xl font-semibold text-white">Dari Browser Langsung ke DAW Anda</h3>
              <p class="text-sm text-[#C4C7BA] max-w-[54ch] leading-relaxed">
                Rekam, potong segmen dengan trimmer bawaan, evaluasi lewat DSP server, lalu ekspor hasil notasi ke berkas MIDI (.mid) atau rapor PDF siap cetak.
              </p>
              <div class="flex flex-wrap items-center gap-2 pt-2 text-xs">
                <span class="px-3 py-2 rounded-[8px] bg-[#191917] border border-white/[0.08] text-[#C4C7BA]">Web Audio API</span>
                <span class="text-[#52525B]">/</span>
                <span class="px-3 py-2 rounded-[8px] bg-[#1A2204] border border-[#3E520A] text-[#D5FF40] font-medium">VocalSense DSP</span>
                <span class="text-[#52525B]">/</span>
                <span class="px-3 py-2 rounded-[8px] bg-[#191917] border border-white/[0.08] text-[#C4C7BA]">MIDI &amp; PDF</span>
              </div>
            </div>

            <div class="relative lg:col-span-5 h-[220px] lg:h-full min-h-[240px] overflow-hidden">
              <img
                src="/visual-daw-export.jpg"
                alt="Antarmuka audio dan konsol fader studio matte-black"
                class="w-full h-full object-cover block"
              />
              <div
                class="pointer-events-none absolute inset-0"
                style="background: linear-gradient(to right, #141413 0%, rgba(20,20,19,0.3) 35%, rgba(20,20,19,0.05) 100%);"
                aria-hidden="true"
              ></div>
            </div>
          </div>
        </div>
      </section>

      <!-- ========================================================
           3. MAESTRO AI VOCAL COACH SPOTLIGHT
           ======================================================== -->
      <section class="reveal-section py-20 lg:py-28 border-t border-white/[0.08]">
        <div class="max-w-[1520px] mx-auto px-5 sm:px-8 lg:px-12 grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
          <!-- Left 5-col: Editorial Value Prop -->
          <div class="lg:col-span-5 flex flex-col items-start gap-5">
            <span class="text-xs font-medium text-[#A1A1AA]">Maestro AI Vocal Coach</span>
            <h2 class="text-3xl sm:text-4xl lg:text-[42px] font-semibold tracking-[-0.025em] leading-[1.12] text-white">
              Evaluasi AI yang membaca sinyal suara Anda
            </h2>
            <p class="text-sm sm:text-[15px] text-[#C4C7BA] leading-relaxed">
              Maestro AI tidak memberi saran generik. Setiap rekomendasi, kurikulum latihan harian, dan jawaban konsultasi dibangun langsung dari data DSP rekaman terakhir Anda.
            </p>

            <div class="w-full divide-y divide-white/[0.08] border-y border-white/[0.08] text-sm">
              <div class="py-3.5">
                <div class="font-medium text-white">Diagnosis Berbasis Telemetri DSP</div>
                <p class="text-xs sm:text-sm text-[#A1A1AA] mt-0.5">
                  Membaca langsung skor akurasi pitch, resonansi 3-pita, vibrato, dan napas dari sesi Anda.
                </p>
              </div>
              <div class="py-3.5">
                <div class="font-medium text-white">Kurikulum Latihan Adaptif 5 hingga 14 Hari</div>
                <p class="text-xs sm:text-sm text-[#A1A1AA] mt-0.5">
                  Otomatis menyusun silabus SOVT, tangga nada, hingga arpeggio lengkap dengan panduan visual interaktif.
                </p>
              </div>
              <div class="py-3.5">
                <div class="font-medium text-white">Konsultasi Teknik Vokal Interaktif</div>
                <p class="text-xs sm:text-sm text-[#A1A1AA] mt-0.5">
                  Tanyakan kendala passaggio, ketegangan rahang, atau stabilitas nada langsung di halaman Kurikulum.
                </p>
              </div>
            </div>

            <router-link
              to="/curriculum"
              class="h-11 px-6 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#0E0E0D] font-semibold text-sm inline-flex items-center justify-center transition-[background-color,transform] duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
            >
              Buka Maestro AI Coach
            </router-link>
          </div>

          <!-- Right 7-col: Interactive Maestro AI Diagnosis Example -->
          <div class="lg:col-span-7 relative rounded-[16px] bg-[#141413] border border-white/[0.08] p-6 sm:p-8 flex flex-col gap-6 overflow-hidden">
            <div class="relative flex flex-wrap items-center justify-between gap-3">
              <div class="flex items-center gap-2.5">
                <img src="/favicon.svg" alt="" class="w-5 h-5 object-contain" aria-hidden="true" />
                <span class="text-sm font-medium text-white">Contoh Evaluasi Maestro AI</span>
              </div>
              <span class="text-xs text-[#A1A1AA]">Pilih skenario kendala vokal</span>
            </div>

            <!-- Scenario Selector Tabs -->
            <div class="relative flex flex-wrap gap-2" role="tablist" aria-label="Skenario evaluasi Maestro AI">
              <button
                v-for="(item, idx) in coachScenarios"
                :key="item.id"
                type="button"
                role="tab"
                :aria-selected="activeCoachIdx === idx"
                @click="activeCoachIdx = idx"
                class="h-10 px-4 rounded-[8px] text-xs font-medium border transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
                :class="activeCoachIdx === idx
                  ? 'bg-[#191917] border-[#D5FF40]/60 text-[#D5FF40]'
                  : 'bg-[#0E0E0D] border-white/[0.08] text-[#C4C7BA] hover:text-white hover:border-white/[0.18]'"
              >
                {{ item.label }}
              </button>
            </div>

            <!-- Active Diagnosis & Prescription Readout -->
            <div class="relative flex flex-col gap-5 pt-4 border-t border-white/[0.08]">
              <div class="flex flex-wrap items-center justify-between gap-2 text-xs">
                <span class="text-[#A1A1AA]">Temuan DSP terdeteksi</span>
                <span class="text-[#D5FF40] font-medium">{{ activeCoachScenario.dspSignal }}</span>
              </div>

              <div class="flex flex-col gap-2">
                <div class="text-xs text-[#A1A1AA]">Analisis Maestro AI</div>
                <p class="text-sm sm:text-base text-white leading-relaxed">
                  {{ activeCoachScenario.diagnosis }}
                </p>
              </div>

              <div class="grid grid-cols-1 sm:grid-cols-2 gap-6 pt-4 border-t border-white/[0.08]">
                <div>
                  <div class="text-xs text-[#A1A1AA] mb-1">Latihan yang diresepkan</div>
                  <div class="text-sm font-medium text-white">{{ activeCoachScenario.prescriptionTitle }}</div>
                  <p class="text-xs text-[#C4C7BA] leading-relaxed mt-1">
                    {{ activeCoachScenario.prescriptionDetail }}
                  </p>
                </div>
                <div>
                  <div class="text-xs text-[#A1A1AA] mb-1">Fokus parameter</div>
                  <div class="text-sm font-medium text-white">{{ activeCoachScenario.targetMetric }}</div>
                  <p class="text-xs text-[#C4C7BA] leading-relaxed mt-1">
                    Langsung tersedia sebagai modul panduan visual interaktif dengan pelacakan mikrofon live.
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- ========================================================
           4. LIVE INTERACTIVE SANDBOX
           ======================================================== -->
      <section class="reveal-section py-20 lg:py-28 border-t border-white/[0.08] bg-[#141413]/40">
        <div class="max-w-[1520px] mx-auto px-5 sm:px-8 lg:px-12 flex flex-col gap-10">
          <div class="text-center max-w-[720px] mx-auto">
            <h2 class="text-3xl sm:text-4xl lg:text-[44px] font-semibold tracking-[-0.025em] text-white mb-3">
              Uji Mesin Audio Secara Langsung
            </h2>
            <p class="text-sm sm:text-base text-[#C4C7BA]">
              Tekan tuts piano untuk mendengar nada referensi, atau aktifkan mikrofon untuk melihat spektrum FFT dan ketepatan nada suara Anda.
            </p>
          </div>

          <HomeAcousticSandbox />
        </div>
      </section>

      <!-- ========================================================
           5. WIDE ASYMMETRIC TECHNICAL SUITE (7+5 and 5+7)
           ======================================================== -->
      <section class="reveal-section py-20 lg:py-28 border-t border-white/[0.08]">
        <div class="max-w-[1520px] mx-auto px-5 sm:px-8 lg:px-12 flex flex-col gap-10 lg:gap-12">
          <div class="text-center max-w-[720px] mx-auto">
            <h2 class="text-3xl sm:text-4xl lg:text-[44px] font-semibold tracking-[-0.025em] leading-[1.12] text-white mb-4">
              Dirancang untuk Detail Teknis Vokal
            </h2>
            <p class="text-sm sm:text-base text-[#C4C7BA]">
              Empat instrumen analisis yang saling terhubung untuk membantu penyanyi dan pelatih memantau perkembangan secara objektif.
            </p>
          </div>

          <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 lg:gap-8">
            <!-- 7-col: Klasifikasi Fach -->
            <div class="lg:col-span-7 rounded-[16px] bg-[#141413] border border-white/[0.08] p-6 sm:p-8 flex flex-col justify-between gap-6">
              <div>
                <span class="text-xs text-[#A1A1AA]"><span class="font-mono tabular-nums">01</span> / Rentang vokal</span>
                <h3 class="text-xl sm:text-2xl font-semibold text-white mt-2 mb-2">Klasifikasi Rentang Fach</h3>
                <p class="text-sm sm:text-[15px] text-[#C4C7BA] leading-relaxed max-w-[56ch]">
                  Pemetaan otomatis 6 kategori suara (Bass hingga Sopran) pada tuts piano interaktif yang tersimpan langsung ke profil untuk menyesuaikan kunci latihan.
                </p>
              </div>
              <div class="grid grid-cols-2 sm:grid-cols-3 gap-x-6 gap-y-4 pt-5 border-t border-white/[0.08]">
                <div v-for="fach in fachRanges" :key="fach.name" class="flex flex-col gap-0.5">
                  <span class="text-sm font-medium text-white">{{ fach.name }}</span>
                  <span class="text-xs text-[#A1A1AA]">{{ fach.range }}</span>
                </div>
              </div>
              <router-link to="/range-finder" class="text-sm font-medium text-[#D5FF40] hover:underline self-start">
                Uji Jangkauan Vokal
              </router-link>
            </div>

            <!-- 5-col: Rapor 5 Pilar -->
            <div class="lg:col-span-5 rounded-[16px] bg-[#141413] border border-white/[0.08] p-6 sm:p-8 flex flex-col justify-between gap-6">
              <div>
                <span class="text-xs text-[#A1A1AA]"><span class="font-mono tabular-nums">02</span> / Diagnostik</span>
                <h3 class="text-xl sm:text-2xl font-semibold text-white mt-2 mb-2">Rapor Diagnostik 5 Pilar</h3>
                <p class="text-sm sm:text-[15px] text-[#C4C7BA] leading-relaxed">
                  Setiap sesi rekaman menghasilkan evaluasi objektif dalam 5 dimensi akustik siap cetak PDF.
                </p>
              </div>
              <div class="divide-y divide-white/[0.08] border-y border-white/[0.08] text-sm">
                <div class="py-2.5 flex items-center justify-between"><span class="text-white">Akurasi Intonasi</span><span class="text-xs text-[#A1A1AA]">Deviasi cents</span></div>
                <div class="py-2.5 flex items-center justify-between"><span class="text-white">Stabilitas Nada</span><span class="text-xs text-[#A1A1AA]">Konsistensi F0</span></div>
                <div class="py-2.5 flex items-center justify-between"><span class="text-white">Kontrol Vibrato</span><span class="text-xs text-[#A1A1AA]"><span class="font-mono tabular-nums">5 - 7</span> Hz alami</span></div>
                <div class="py-2.5 flex items-center justify-between"><span class="text-white">Resonansi &amp; Napas</span><span class="text-xs text-[#A1A1AA]">3-Pita Welch PSD</span></div>
              </div>
              <router-link to="/report" class="text-sm font-medium text-[#D5FF40] hover:underline self-start">
                Lihat Rapor Vokal
              </router-link>
            </div>

            <!-- 5-col: Komparasi DTW -->
            <div class="lg:col-span-5 rounded-[16px] bg-[#141413] border border-white/[0.08] p-6 sm:p-8 flex flex-col justify-between gap-6">
              <div>
                <span class="text-xs text-[#A1A1AA]"><span class="font-mono tabular-nums">03</span> / Komparasi</span>
                <h3 class="text-xl sm:text-2xl font-semibold text-white mt-2 mb-2">Komparasi Take A/B (DTW)</h3>
                <p class="text-sm sm:text-[15px] text-[#C4C7BA] leading-relaxed">
                  Bandingkan dua rekaman berbeda dengan Dynamic Time Warping untuk melihat progres akurasi nada, keselarasan ritme, dan selisih stabilitas.
                </p>
              </div>
              <div class="grid grid-cols-3 gap-4 pt-5 border-t border-white/[0.08]">
                <div>
                  <div class="text-xs text-[#A1A1AA]">Metrik <span class="font-mono tabular-nums">01</span></div>
                  <div class="text-xs sm:text-sm font-medium text-white mt-1">Pitch Match</div>
                </div>
                <div>
                  <div class="text-xs text-[#A1A1AA]">Metrik <span class="font-mono tabular-nums">02</span></div>
                  <div class="text-xs sm:text-sm font-medium text-white mt-1">Tempo Sync</div>
                </div>
                <div>
                  <div class="text-xs text-[#A1A1AA]">Metrik <span class="font-mono tabular-nums">03</span></div>
                  <div class="text-xs sm:text-sm font-medium text-[#D5FF40] mt-1">Stability Delta</div>
                </div>
              </div>
              <router-link to="/comparison" class="text-sm font-medium text-[#D5FF40] hover:underline self-start">
                Buka Komparasi Audio
              </router-link>
            </div>

            <!-- 7-col: Audio Trimmer & Ekspor MIDI -->
            <div class="lg:col-span-7 rounded-[16px] bg-[#141413] border border-white/[0.08] p-6 sm:p-8 flex flex-col justify-between gap-6">
              <div>
                <span class="text-xs text-[#A1A1AA]"><span class="font-mono tabular-nums">04</span> / Produksi DAW</span>
                <h3 class="text-xl sm:text-2xl font-semibold text-white mt-2 mb-2">Audio Trimmer &amp; Ekspor MIDI</h3>
                <p class="text-sm sm:text-[15px] text-[#C4C7BA] leading-relaxed max-w-[58ch]">
                  Potong segmen rekaman dengan presisi sebelum dievaluasi, lalu ekspor lintasan nada vokal ke berkas .mid untuk Ableton Live, Logic Pro, atau FL Studio.
                </p>
              </div>
              <div class="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-5 border-t border-white/[0.08]">
                <div>
                  <div class="text-xs text-[#A1A1AA]">Input Audio</div>
                  <div class="text-xs sm:text-sm font-medium text-white mt-1">WAV / MP3 / FLAC</div>
                </div>
                <div>
                  <div class="text-xs text-[#A1A1AA]">Validasi</div>
                  <div class="text-xs sm:text-sm font-medium text-white mt-1">Magic Bytes</div>
                </div>
                <div>
                  <div class="text-xs text-[#A1A1AA]">Ekspor DAW</div>
                  <div class="text-xs sm:text-sm font-medium text-[#D5FF40] mt-1">Standar .mid</div>
                </div>
                <div>
                  <div class="text-xs text-[#A1A1AA]">Privasi</div>
                  <div class="text-xs sm:text-sm font-medium text-white mt-1">Akses Pemilik</div>
                </div>
              </div>
              <router-link to="/studio" class="text-sm font-medium text-[#D5FF40] hover:underline self-start">
                Coba di Studio
              </router-link>
            </div>
          </div>
        </div>
      </section>

      <!-- ========================================================
           6. PRICING (DOKU Checkout)
           ======================================================== -->
      <section class="reveal-section py-20 lg:py-28 border-t border-white/[0.08] bg-[#141413]/40">
        <div class="max-w-[1520px] mx-auto px-5 sm:px-8 lg:px-12 flex flex-col gap-10 lg:gap-12">
          <div class="text-center flex flex-col items-center gap-4">
            <h2 class="text-3xl sm:text-4xl lg:text-[44px] font-semibold tracking-[-0.025em] text-white">
              Pilih Paket Sesuai Kebutuhan Anda
            </h2>
            <p class="text-sm sm:text-base text-[#C4C7BA] max-w-[600px]">
              Pembayaran diproses aman melalui DOKU Checkout (QRIS, Virtual Account, E-Wallet, Kartu Kredit).
            </p>

            <div class="inline-flex p-1 rounded-[10px] bg-[#141413] border border-white/[0.08]">
              <button
                type="button"
                @click="billingInterval = 'monthly'"
                class="h-10 px-5 rounded-[6px] text-xs sm:text-sm font-medium transition-colors cursor-pointer"
                :class="billingInterval === 'monthly' ? 'bg-[#191917] text-white border border-white/[0.1]' : 'text-[#A1A1AA] hover:text-white'"
              >
                Bulanan
              </button>
              <button
                type="button"
                @click="billingInterval = 'yearly'"
                class="h-10 px-5 rounded-[6px] text-xs sm:text-sm font-semibold transition-colors cursor-pointer"
                :class="billingInterval === 'yearly' ? 'bg-[#D5FF40] text-[#0E0E0D]' : 'text-[#A1A1AA] hover:text-white'"
              >
                Tahunan (Hemat 25%)
              </button>
            </div>
          </div>

          <!-- 3-Column Pricing -->
          <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 lg:gap-8 items-stretch">
            <!-- Free Singer -->
            <div class="rounded-[16px] bg-[#141413] border border-white/[0.08] p-6 sm:p-8 flex flex-col justify-between gap-8">
              <div>
                <div class="text-sm font-medium text-[#A1A1AA] mb-3">Free Singer</div>
                <div class="text-4xl font-semibold text-white tracking-tight">
                  <span class="font-mono tabular-nums">Rp 0</span> <span class="text-sm font-normal text-[#A1A1AA]">/ trial</span>
                </div>
                <p class="text-sm text-[#C4C7BA] mt-3 mb-7">
                  Untuk mencoba akurasi deteksi nada dan tes jangkauan suara.
                </p>
                <ul class="space-y-3 text-sm text-[#C4C7BA]">
                  <li class="flex items-center gap-2.5"><span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>Chromatic Tuner &amp; Range Finder</li>
                  <li class="flex items-center gap-2.5"><span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>3x rekaman &amp; simpan rapor</li>
                  <li class="flex items-center gap-2.5"><span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>Durasi hingga 60 detik / take</li>
                  <li class="flex items-center gap-2.5"><span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>Analisis DSP 5 pilar dasar</li>
                </ul>
              </div>
              <router-link
                to="/register"
                class="h-12 w-full rounded-[8px] bg-[#191917] hover:bg-[#22221F] border border-white/[0.1] text-sm font-medium text-white flex items-center justify-center transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
              >
                Mulai Gratis
              </router-link>
            </div>

            <!-- Highlighted Center Card: Pro Studio -->
            <div class="relative rounded-[16px] bg-[#191917] border border-[#D5FF40]/45 p-6 sm:p-8 flex flex-col justify-between gap-8 overflow-hidden">
              <div class="relative">
                <div class="flex items-center justify-between gap-2 mb-3">
                  <span class="text-sm text-[#D5FF40] font-medium">Pro Studio</span>
                  <span class="text-xs font-medium text-[#D5FF40]">Rekomendasi</span>
                </div>
                <div class="text-4xl font-semibold text-white tracking-tight">
                  <span class="font-mono tabular-nums">{{ billingInterval === 'yearly' ? 'Rp 59.250' : 'Rp 79.000' }}</span>
                  <span class="text-sm font-normal text-[#A1A1AA]">/ bln</span>
                </div>
                <p class="text-sm text-[#C4C7BA] mt-3 mb-7">
                  {{ billingInterval === 'yearly' ? 'Ditagih Rp 711.000 per tahun via DOKU.' : 'Ditagih bulanan via DOKU, tanpa auto-debit paksa.' }}
                </p>
                <ul class="space-y-3 text-sm text-white">
                  <li class="flex items-center gap-2.5"><span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>Rekaman &amp; simpan rapor tanpa batas</li>
                  <li class="flex items-center gap-2.5"><span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>Durasi hingga 300 detik (5 menit)</li>
                  <li class="flex items-center gap-2.5"><span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>Kurikulum visual interaktif &amp; Maestro AI</li>
                  <li class="flex items-center gap-2.5"><span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>Ekspor rapor PDF siap cetak</li>
                </ul>
              </div>
              <router-link
                to="/billing"
                class="relative h-12 w-full rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#0E0E0D] text-sm font-semibold flex items-center justify-center transition-[background-color,transform] duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
              >
                Pilih Pro Studio
              </router-link>
            </div>

            <!-- Conservatory Master -->
            <div class="rounded-[16px] bg-[#141413] border border-white/[0.08] p-6 sm:p-8 flex flex-col justify-between gap-8">
              <div>
                <div class="text-sm font-medium text-[#A1A1AA] mb-3">Conservatory Master</div>
                <div class="text-4xl font-semibold text-white tracking-tight">
                  <span class="font-mono tabular-nums">{{ billingInterval === 'yearly' ? 'Rp 111.750' : 'Rp 149.000' }}</span>
                  <span class="text-sm font-normal text-[#A1A1AA]">/ bln</span>
                </div>
                <p class="text-sm text-[#C4C7BA] mt-3 mb-7">
                  {{ billingInterval === 'yearly' ? 'Ditagih Rp 1.341.000 per tahun via DOKU.' : 'Untuk pelatih vokal, produser, dan studio rekaman.' }}
                </p>
                <ul class="space-y-3 text-sm text-[#C4C7BA]">
                  <li class="flex items-center gap-2.5"><span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>Semua fitur Pro Studio</li>
                  <li class="flex items-center gap-2.5"><span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>Durasi hingga 900 detik (15 menit)</li>
                  <li class="flex items-center gap-2.5"><span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>Ekspor file MIDI (.mid) untuk DAW</li>
                  <li class="flex items-center gap-2.5"><span class="w-1.5 h-1.5 rounded-full bg-[#52525B] shrink-0"></span>Komparasi audio A/B (DTW)</li>
                </ul>
              </div>
              <router-link
                to="/billing"
                class="h-12 w-full rounded-[8px] bg-[#191917] hover:bg-[#22221F] border border-white/[0.1] hover:border-white/[0.2] text-sm font-medium text-white flex items-center justify-center transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
              >
                Pilih Conservatory Master
              </router-link>
            </div>
          </div>

          <!-- Bottom Full-Width DOKU Payment Bar -->
          <div class="rounded-[16px] bg-[#141413] border border-white/[0.08] p-6 sm:p-8 flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div>
              <div class="text-xs font-medium text-[#A1A1AA] mb-1.5">Pembayaran resmi DOKU Checkout</div>
              <h3 class="text-xl font-semibold text-white">Transaksi Transparan dengan Verifikasi Otomatis</h3>
              <p class="text-sm text-[#C4C7BA] mt-1">
                Mendukung QRIS, BCA VA, Mandiri VA, BNI VA, BRI VA, OVO, DANA, ShopeePay, dan Kartu Kredit.
              </p>
            </div>
            <router-link
              to="/billing"
              class="h-11 px-6 rounded-[8px] bg-[#191917] hover:bg-[#22221F] border border-white/[0.1] hover:border-white/[0.2] text-sm font-medium text-white flex items-center justify-center shrink-0 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
            >
              Lihat Halaman Billing
            </router-link>
          </div>
        </div>
      </section>

      <!-- ========================================================
           7. FAQ ACCORDION + CLOSING CTA
           ======================================================== -->
      <section class="reveal-section py-20 lg:py-28 border-t border-white/[0.08]">
        <div class="max-w-[1040px] mx-auto px-5 sm:px-8 flex flex-col gap-8">
          <div class="text-center">
            <h2 class="text-3xl sm:text-4xl lg:text-[42px] font-semibold tracking-[-0.025em] text-white mb-3">
              Pertanyaan Seputar Mikrofon, Privasi, dan Paket
            </h2>
            <p class="text-sm sm:text-base text-[#C4C7BA]">
              Jawaban singkat sebelum Anda mulai merekam sesi pertama.
            </p>
          </div>

          <div class="flex flex-col gap-3">
            <div
              v-for="(faq, idx) in faqs"
              :key="faq.q"
              class="rounded-[12px] bg-[#141413] border transition-colors overflow-hidden"
              :class="openFaqIndex === idx ? 'border-white/[0.16]' : 'border-white/[0.08]'"
            >
              <button
                type="button"
                @click="toggleFaq(idx)"
                :aria-expanded="openFaqIndex === idx"
                class="w-full min-h-14 px-6 py-4 text-left flex items-center justify-between gap-4 cursor-pointer text-sm sm:text-base font-medium text-white hover:text-[#D5FF40] transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[#D5FF40]"
              >
                <span>{{ faq.q }}</span>
                <span
                  class="material-symbols-rounded text-[20px] text-[#A1A1AA] transition-transform duration-200 shrink-0"
                  :class="{ 'rotate-180 text-[#D5FF40]': openFaqIndex === idx }"
                >
                  keyboard_arrow_down
                </span>
              </button>
              <div v-show="openFaqIndex === idx" class="px-6 pb-6 text-sm text-[#C4C7BA] leading-relaxed border-t border-white/[0.08] pt-4">
                {{ faq.a }}
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- Closing CTA Card -->
      <section class="reveal-section pb-24 lg:pb-32 px-5 sm:px-8 lg:px-12">
        <div class="relative max-w-[1520px] mx-auto rounded-[16px] bg-[#141413] border border-white/[0.08] p-12 sm:p-16 lg:p-20 text-center overflow-hidden">
          <div class="relative flex flex-col items-center gap-6">
            <div class="w-14 h-14 rounded-[12px] bg-[#191917] border border-white/[0.1] flex items-center justify-center">
              <img src="/favicon.svg" alt="VocalSense AI" class="w-8 h-8 object-contain" />
            </div>

            <h2 class="text-3xl sm:text-4xl lg:text-[44px] font-semibold tracking-[-0.025em] text-white max-w-[640px] leading-[1.12]">
              Mulai Ukur Akurasi Vokal Anda di Browser
            </h2>

            <p class="text-sm sm:text-base text-[#C4C7BA] max-w-[520px]">
              Buka studio langsung di browser tanpa instalasi plugin dan rekam sesi pertama Anda hari ini.
            </p>

            <router-link
              to="/studio"
              class="mt-1 h-12 px-8 rounded-[8px] bg-[#D5FF40] hover:bg-[#c6f030] text-[#0E0E0D] font-semibold text-sm sm:text-[15px] inline-flex items-center justify-center transition-[background-color,transform] duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
            >
              Buka Studio
            </router-link>
          </div>
        </div>
      </section>

    </main>

    <!-- ========================================================
         8. COMPACT FOOTER
         ======================================================== -->
    <footer class="border-t border-white/[0.08] bg-[#0E0E0D] py-10 text-xs sm:text-sm text-[#A1A1AA]">
      <div class="max-w-[1520px] mx-auto px-5 sm:px-8 lg:px-12 flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div class="flex items-center gap-3">
          <img src="/favicon.svg" alt="VocalSense AI" class="w-6 h-6 object-contain shrink-0" />
          <span class="font-medium text-white">VocalSense AI</span>
          <span class="text-[#52525B]">/</span>
          <span>Workstation Analisis Vokal DSP</span>
        </div>

        <div class="flex flex-wrap items-center gap-x-7 gap-y-2 text-[#C4C7BA]">
          <router-link to="/studio" class="hover:text-white transition-colors">Studio</router-link>
          <router-link to="/tuner" class="hover:text-white transition-colors">Tuner</router-link>
          <router-link to="/billing" class="hover:text-white transition-colors">Paket</router-link>
          <router-link to="/terms" class="hover:text-white transition-colors">Syarat &amp; Ketentuan</router-link>
          <router-link to="/privacy" class="hover:text-white transition-colors">Privasi</router-link>
          <router-link to="/refund" class="hover:text-white transition-colors">Refund</router-link>
        </div>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue';
import Navbar from '../components/Navbar.vue';
import HomeAcousticSandbox from '../components/HomeAcousticSandbox.vue';

const billingInterval = ref('yearly');
const openFaqIndex = ref(0);
const activeCoachIdx = ref(0);

const coachScenarios = [
  {
    id: 'flat-high',
    label: 'Intonasi Flat di Nada Tinggi',
    dspSignal: 'Deviasi F0: -28 sen pada transisi C4 ke G4',
    diagnosis: 'Nada cenderung turun saat memasuki zona passaggio karena tekanan napas subglotal melemah dan rahang bawah sedikit mengunci.',
    prescriptionTitle: 'Arpeggio Pentatonik & Lip Trill',
    prescriptionDetail: 'Mulai dengan 8 menit SOVT lip trill untuk menyamakan aliran napas, lalu lanjutkan arpeggio ringan pada vokal Nee dan Nay.',
    targetMetric: 'Presisi Pitch (±20 sen)',
  },
  {
    id: 'throat-tension',
    label: 'Suara Terasa di Tenggorokan',
    dspSignal: 'Resonansi Mask rendah, energi dominan di pita rendah',
    diagnosis: 'Proyeksi suara tertahan di pangkal tenggorokan sehingga pita suara cepat lelah saat menyanyikan frasa panjang.',
    prescriptionTitle: 'Eksplorasi Formant Ah ke Uh',
    prescriptionDetail: 'Tahan nada sustain 4 ketuk sambil menggeser bentuk mulut dari Ah ke Uh untuk memindahkan getaran ke area mask (300 hingga 1000 Hz).',
    targetMetric: 'Keseimbangan Resonansi 3-Pita',
  },
  {
    id: 'vibrato-unstable',
    label: 'Vibrato Tidak Stabil',
    dspSignal: 'Laju modulasi di luar rentang alami 5 hingga 7 Hz',
    diagnosis: 'Ayunan nada terlalu cepat atau baru muncul di akhir frasa dengan kedalaman yang tidak merata karena ketegangan otot laring.',
    prescriptionTitle: 'Sustain Straight-to-Vibrato 5.5 Hz',
    prescriptionDetail: 'Tahan nada lurus sempurna selama 2 ketuk pertama, lalu lepaskan ayunan vibrato perlahan mengikuti koridor target visual.',
    targetMetric: 'Kontrol Vibrato & Stabilitas F0',
  },
];

const activeCoachScenario = computed(() => coachScenarios[activeCoachIdx.value]);

const fachRanges = [
  { name: 'Bass', range: 'E2 - E4', leftPct: 0, widthPct: 54 },
  { name: 'Bariton', range: 'G2 - G4', leftPct: 7, widthPct: 54 },
  { name: 'Tenor', range: 'C3 - C5', leftPct: 18, widthPct: 54 },
  { name: 'Alto', range: 'F3 - F5', leftPct: 30, widthPct: 54 },
  { name: 'Mezzo-Sopran', range: 'G3 - G5', leftPct: 34, widthPct: 54 },
  { name: 'Sopran', range: 'C4 - C6', leftPct: 45, widthPct: 55 },
];

const faqs = [
  {
    q: 'Apakah harus memakai mikrofon kondensor studio?',
    a: 'Tidak wajib. Detektor nada kami memakai pre-emphasis filter dan noise gate yang menyaring kebisingan latar ringan, sehingga mikrofon bawaan laptop atau headset sudah cukup untuk berlatih.',
  },
  {
    q: 'Bagaimana keamanan rekaman suara yang saya unggah?',
    a: 'Setiap berkas audio rekaman dilindungi autentikasi dan verifikasi kepemilikan akun sehingga hanya Anda yang dapat memutarnya. Anda juga dapat menghapus riwayat dan berkas audio kapan saja.',
  },
  {
    q: 'Metode pembayaran apa saja yang didukung untuk paket berbayar?',
    a: 'Pembayaran diproses melalui DOKU Checkout yang mendukung QRIS, Virtual Account bank (BCA, Mandiri, BNI, BRI, Permata), E-Wallet (OVO, DANA, ShopeePay), serta Kartu Kredit dan Debit.',
  },
  {
    q: 'Bagaimana cara mengekspor hasil nyanyian ke file MIDI?',
    a: 'Pada paket Conservatory Master, buka halaman Rapor Vokal setelah merekam lalu klik tombol Ekspor MIDI untuk mengunduh berkas .mid yang bisa langsung dimasukkan ke Ableton, Logic Pro, atau FL Studio.',
  },
];

function toggleFaq(index) {
  openFaqIndex.value = openFaqIndex.value === index ? -1 : index;
}

let observer = null;
onMounted(() => {
  if (typeof window === 'undefined' || !('IntersectionObserver' in window)) return;
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const sections = document.querySelectorAll('.reveal-section');
  if (reduced) {
    sections.forEach((el) => el.classList.add('is-visible'));
    return;
  }
  observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.08 }
  );
  sections.forEach((el) => observer.observe(el));
});

onUnmounted(() => {
  if (observer) observer.disconnect();
});
</script>

<style scoped>
.reveal-section {
  opacity: 0;
  transform: translateY(18px);
  transition: opacity 0.55s cubic-bezier(0.16, 1, 0.3, 1), transform 0.55s cubic-bezier(0.16, 1, 0.3, 1);
}
.reveal-section.is-visible {
  opacity: 1;
  transform: translateY(0);
}
@media (prefers-reduced-motion: reduce) {
  .reveal-section {
    opacity: 1;
    transform: none;
    transition: none;
  }
}
</style>
