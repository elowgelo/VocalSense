<template>
  <div class="min-h-screen bg-[#0A0A0A] text-white font-['Poppins'] px-4 sm:px-8 py-4 flex flex-col gap-3.5 selection:bg-[#D5FF40] selection:text-[#0F0F0F]">
    <!-- Top_Nav (48px Unified Header) -->
    <header class="h-12 shrink-0 rounded-[10px] bg-[#141413] border border-[#282824] px-4 flex items-center justify-between gap-4">
      <div class="flex items-center gap-3 min-w-0">
        <button
          type="button"
          data-testid="admin-burger-btn"
          @click="isNavOpen = true"
          class="w-8 h-8 rounded-[6px] bg-[#0D0D0C] border border-[#282824] hover:border-[#3E520A] hover:text-[#D5FF40] flex items-center justify-center text-white transition-colors cursor-pointer shrink-0"
          title="Menu Navigasi Studio"
        >
          <span class="material-symbols-rounded text-[18px]">menu</span>
        </button>

        <router-link to="/" class="text-[13.5px] font-semibold text-white hover:text-[#D5FF40] transition-colors shrink-0">
          VocalSense AI
        </router-link>
        <span class="text-[#6E7179] text-sm">/</span>
        <span class="text-[12.5px] font-medium text-[#C4C7BA] truncate">Panel Administrator</span>

        <span
          class="hidden md:inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-[5px] bg-[#1A2204] border border-[#3E520A] text-[10.5px] font-semibold text-[#D5FF40]"
        >
          {{ activeTab === 'analytics' ? 'Laporan Finansial dan Telemetri AI' : (activeTab === 'audit' ? 'Log Audit dan Keamanan' : 'Manajemen Pengguna') }}
        </span>
      </div>

      <div class="flex items-center gap-2 shrink-0">
        <span class="hidden xl:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[6px] bg-[#111110] border border-[#262622] text-[10.5px] text-[#8E8E93]">
          {{ executiveSummary?.db_engine || 'SQLite' }}: Sinkron Real-time
        </span>

        <!-- Sub-view Switcher -->
        <div class="hidden sm:flex items-center rounded-[7px] bg-[#0D0D0C] border border-[#282824] p-0.5 text-[11px]">
          <button
            type="button"
            @click="switchTab('users')"
            class="px-2.5 py-1 rounded-[5px] cursor-pointer transition-colors"
            :class="activeTab === 'users' ? 'bg-[#1A2204] text-[#D5FF40] font-semibold' : 'text-[#8E8E93] hover:text-white'"
          >
            Pengguna
          </button>
          <button
            type="button"
            @click="switchTab('analytics')"
            class="px-2.5 py-1 rounded-[5px] cursor-pointer transition-colors"
            :class="activeTab === 'analytics' ? 'bg-[#1A2204] text-[#D5FF40] font-semibold' : 'text-[#8E8E93] hover:text-white'"
          >
            Finansial dan AI
          </button>
          <button
            type="button"
            @click="switchTab('audit')"
            class="px-2.5 py-1 rounded-[5px] cursor-pointer transition-colors"
            :class="activeTab === 'audit' ? 'bg-[#1A2204] text-[#D5FF40] font-semibold' : 'text-[#8E8E93] hover:text-white'"
          >
            Audit Log
          </button>
        </div>

        <router-link to="/profile" class="hidden lg:flex items-center gap-2 h-8 px-2.5 rounded-[7px] bg-[#0D0D0C] border border-[#282824] hover:border-[#D5FF40] cursor-pointer transition-colors" title="Profil Administrator">
          <span class="w-5 h-5 rounded-full bg-[#282824] border border-[#3F3F3E] text-[9.5px] font-bold text-[#D5FF40] flex items-center justify-center overflow-hidden shrink-0">
            <UserAvatar :src="adminAvatar" :alt="adminName || 'Admin'" :initials="adminInitials" img-class="w-full h-full object-cover rounded-full" />
          </span>
          <span class="text-[11px] font-medium text-[#C4C7BA]">{{ adminName }}</span>
        </router-link>
      </div>
    </header>

    <!-- Mobile Tab Switcher (< md screens) -->
    <div class="flex md:hidden items-center rounded-[8px] bg-[#141413] border border-[#282824] p-1 text-[11.5px] overflow-x-auto shrink-0 gap-1">
      <button
        type="button"
        @click="switchTab('users')"
        class="flex-1 py-1.5 px-3 rounded-[6px] text-center whitespace-nowrap cursor-pointer transition-colors"
        :class="activeTab === 'users' ? 'bg-[#1A2204] text-[#D5FF40] font-semibold border border-[#3E520A]' : 'text-[#8E8E93] hover:text-white'"
      >
        Pengguna
      </button>
      <button
        type="button"
        @click="switchTab('analytics')"
        class="flex-1 py-1.5 px-3 rounded-[6px] text-center whitespace-nowrap cursor-pointer transition-colors"
        :class="activeTab === 'analytics' ? 'bg-[#1A2204] text-[#D5FF40] font-semibold border border-[#3E520A]' : 'text-[#8E8E93] hover:text-white'"
      >
        Finansial dan AI
      </button>
      <button
        type="button"
        @click="switchTab('audit')"
        class="flex-1 py-1.5 px-3 rounded-[6px] text-center whitespace-nowrap cursor-pointer transition-colors"
        :class="activeTab === 'audit' ? 'bg-[#1A2204] text-[#D5FF40] font-semibold border border-[#3E520A]' : 'text-[#8E8E93] hover:text-white'"
      >
        Audit Log
      </button>
    </div>

    <!-- 403 Access Restricted View for Non-Superadmin -->
    <section
      v-if="accessDenied"
      class="flex-1 flex items-center justify-center py-16"
    >
      <div class="max-w-md w-full rounded-[14px] bg-[#141413] border border-[#4D1414] p-6 text-center space-y-4">
        <div class="w-11 h-11 mx-auto rounded-[10px] bg-[#240A0A] border border-[#4D1414] text-[#EF4444] flex items-center justify-center">
          <span class="material-symbols-rounded text-[22px]">lock</span>
        </div>
        <div class="space-y-1">
          <h1 class="text-base font-bold text-white">Akses Administrator Dibatasi (403)</h1>
          <p class="text-xs text-[#A1A1AA]">
            Halaman ini khusus untuk akun berhak akses <span class="text-white font-semibold">Superadmin</span>. Akun Anda saat ini tidak memiliki otorisasi manajemen sistem.
          </p>
        </div>
        <div class="flex items-center justify-center gap-2.5 pt-2">
          <router-link
            to="/studio"
            class="h-9 px-4 rounded-[8px] bg-[#0D0D0C] border border-[#282824] hover:border-[#3E520A] text-xs font-medium text-white flex items-center"
          >
            Kembali ke Studio
          </router-link>
          <router-link
            to="/login"
            class="h-9 px-4 rounded-[8px] bg-[#D5FF40] text-[#0F0F0F] text-xs font-semibold flex items-center"
          >
            Masuk sebagai Superadmin
          </router-link>
        </div>
      </div>
    </section>

    <template v-else>
      <!-- Feedback Banner -->
      <div
        v-if="feedbackMsg"
        class="shrink-0 px-4 py-2.5 rounded-[8px] text-xs flex items-center justify-between border"
        :class="feedbackError ? 'bg-[#240A0A] border-[#4D1414] text-[#EF4444]' : 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]'"
      >
        <span>{{ feedbackMsg }}</span>
        <button
          type="button"
          @click="feedbackMsg = ''"
          class="text-[#8E8E93] hover:text-white cursor-pointer"
          aria-label="Tutup notifikasi"
        >
          <span class="material-symbols-rounded text-[14px]">close</span>
        </button>
      </div>

      <!-- ================================================================== -->
      <!-- SCREEN 09: MANAJEMEN PENGGUNA (FR-023)                             -->
      <!-- ================================================================== -->
      <section v-if="activeTab === 'users'" class="flex-1 flex flex-col gap-3.5">
        <!-- Executive Metric Band (3 Zones) -->
        <div class="shrink-0 rounded-[12px] bg-[#111110] border border-[#262622] px-5 py-4 grid grid-cols-1 lg:grid-cols-3 gap-5 lg:divide-x lg:divide-[#242420]">
          <!-- Zone 1 -->
          <div class="space-y-1">
            <div class="flex items-center justify-between gap-2">
              <span class="text-[11px] font-medium text-[#A1A1AA]">Total Penyanyi Terdaftar</span>
              <span class="px-2 py-0.5 rounded-[4px] bg-[#1A2204] text-[#D5FF40] text-[10px] font-semibold">
                {{ executiveSummary?.growth_label || '+0 Baru' }}
              </span>
            </div>
            <div class="text-2xl font-bold text-white tabular-nums">
              {{ formatNum(executiveSummary?.total_users || 0) }}
            </div>
            <div class="text-[11px] text-[#A1A1AA]">
              <span class="font-mono tabular-nums">{{ formatNum(executiveSummary?.active_30d_users || 0) }}</span> aktif 30 hari, <span class="font-mono tabular-nums">{{ formatNum(executiveSummary?.total_archived_sessions || 0) }}</span> sesi vokal terarsip
            </div>
          </div>

          <!-- Zone 2 -->
          <div class="lg:pl-5 space-y-2 flex flex-col justify-center">
            <div class="flex items-center justify-between gap-2 text-[10.5px]">
              <span class="font-medium text-[#A1A1AA]">Distribusi Paket dan Kuota Aktif</span>
              <span class="text-[#8E8E93] tabular-nums">
                Free {{ executiveSummary?.percentages?.free ?? 0 }}%, Pro {{ executiveSummary?.percentages?.pro ?? 0 }}%, Premium {{ executiveSummary?.percentages?.premium ?? 0 }}%
              </span>
            </div>
            <div class="w-full h-2 rounded-full bg-[#0D0D0C] overflow-hidden flex">
              <div class="h-full bg-[#52525B]" :style="{ width: `${executiveSummary?.percentages?.free ?? 0}%` }"></div>
              <div class="h-full bg-[#38BDF8]" :style="{ width: `${executiveSummary?.percentages?.pro ?? 0}%` }"></div>
              <div class="h-full bg-[#D5FF40]" :style="{ width: `${executiveSummary?.percentages?.premium ?? 0}%` }"></div>
            </div>
            <div class="flex items-center gap-4 text-[10.5px] text-[#C4C7BA] tabular-nums">
              <span>{{ executiveSummary?.counts?.free ?? 0 }} Free</span>
              <span class="text-[#38BDF8]">{{ executiveSummary?.counts?.pro ?? 0 }} Pro Vokal</span>
              <span class="text-[#D5FF40]">{{ executiveSummary?.counts?.premium ?? 0 }} Premium</span>
            </div>
          </div>

          <!-- Zone 3 -->
          <div class="lg:pl-5 space-y-1">
            <div class="flex items-center justify-between gap-2">
              <span class="text-[11px] font-medium text-[#A1A1AA]">Keamanan dan Integritas Sistem</span>
              <span
                class="px-2 py-0.5 rounded-[4px] text-[10px] font-semibold"
                :class="(executiveSummary?.security?.suspended_count || 0) > 0 ? 'bg-[#240A0A] text-[#EF4444]' : 'bg-[#1A2204] text-[#D5FF40]'"
              >
                {{ executiveSummary?.security?.suspended_count ?? 0 }} Ditangguhkan
              </span>
            </div>
            <div class="text-[15px] font-semibold text-white">
              {{ executiveSummary?.security?.active_sessions ?? 0 }} Sesi Refresh Aktif
            </div>
            <div class="text-[11px] text-[#A1A1AA]">
              {{ executiveSummary?.security?.audit_logs_count ?? 0 }} catatan log audit tersimpan
            </div>
          </div>
        </div>

        <!-- Filter_Toolbar -->
        <div class="shrink-0 flex flex-col xl:flex-row items-stretch xl:items-center justify-between gap-3">
          <div class="flex items-center gap-2 flex-wrap">
            <!-- Search with Ctrl+K shortcut -->
            <div class="relative w-full sm:w-[300px]">
              <input
                ref="searchInputRef"
                v-model="searchQuery"
                type="text"
                placeholder="Cari nama penyanyi, email, atau USR-ID..."
                @input="onSearchInput"
                class="w-full h-8 rounded-[7px] bg-[#0D0D0C] border border-[#282824] pl-3 pr-14 text-xs text-white placeholder-[#6E7179] focus:outline-none focus:border-[#D5FF40]"
              />
              <span class="absolute right-2 top-1/2 -translate-y-1/2 px-1.5 py-0.5 rounded-[4px] bg-[#191917] border border-[#282824] text-[9.5px] font-medium text-[#8E8E93] pointer-events-none">
                Ctrl+K
              </span>
            </div>

            <!-- Filter Tabs with real counters -->
            <button
              v-for="tab in userFilterTabs"
              :key="tab.id"
              type="button"
              @click="applyUserFilter(tab.id)"
              class="h-7 px-2.5 rounded-[6px] text-[11px] border cursor-pointer transition-colors tabular-nums"
              :class="userFilter === tab.id
                ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40] font-semibold'
                : 'bg-[#111110] border-[#262622] text-[#8E8E93] hover:text-white'"
            >
              {{ tab.label }} ({{ tab.count }})
            </button>
          </div>

          <div class="flex items-center gap-2 shrink-0">
            <button
              type="button"
              @click="handleExportUsersCsv"
              class="h-8 px-3 rounded-[7px] bg-[#0D0D0C] border border-[#282824] hover:border-[#D5FF40]/60 text-[11.5px] font-medium text-white flex items-center gap-1.5 cursor-pointer transition-colors"
            >
              <span class="material-symbols-rounded text-[16px]">download</span>
              Ekspor CSV
            </button>

            <button
              type="button"
              @click="openToolbarTierModal"
              class="h-8 px-3.5 rounded-[7px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#0F0F0F] text-[11.5px] font-semibold flex items-center gap-1.5 cursor-pointer transition-colors"
            >
              <span>Penyesuaian Tier Manual</span>
              <span class="material-symbols-rounded text-[16px]">arrow_forward</span>
            </button>
          </div>
        </div>

        <!-- Open Table Arena (Full Height to Bottom) -->
        <div class="flex-1 flex flex-col justify-between rounded-[12px] bg-[#111110] border border-[#262622] overflow-hidden">
          <div class="overflow-x-auto">
            <table class="w-full text-left text-xs border-collapse">
              <thead>
                <tr class="border-b border-[#242420] bg-[#0D0D0C] text-[11px] font-medium text-[#A1A1AA]">
                  <th class="py-2.5 px-4">ID</th>
                  <th class="py-2.5 px-4">Penyanyi dan Email</th>
                  <th class="py-2.5 px-4">Karakter dan Register</th>
                  <th class="py-2.5 px-4">Tier</th>
                  <th class="py-2.5 px-4">Status</th>
                  <th class="py-2.5 px-4">Stabilitas Nada</th>
                  <th class="py-2.5 px-4">Sesi</th>
                  <th class="py-2.5 px-4">Terdaftar</th>
                  <th class="py-2.5 px-4 text-right">Aksi</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-[#1E1E1B]">
                <tr
                  v-for="u in usersList"
                  :key="u.raw_id"
                  class="transition-colors"
                  :class="u.is_suspended ? 'bg-[#240A0A]/45 hover:bg-[#240A0A]/70' : 'hover:bg-[#161614]'"
                >
                  <td class="py-3 px-4 text-[11.5px] tabular-nums" :class="u.is_suspended ? 'text-[#EF4444]' : 'text-[#D5FF40]'">
                    {{ u.id }}
                  </td>
                  <td class="py-3 px-4">
                    <div class="font-semibold text-white">{{ u.name }}</div>
                    <div class="text-[11px] text-[#A1A1AA]">{{ u.email }}</div>
                  </td>
                  <td class="py-3 px-4 text-[#C4C7BA]">{{ u.fach }}</td>
                  <td class="py-3 px-4">
                    <span
                      class="px-2 py-0.5 rounded-[4px] text-[10px] font-semibold border"
                      :class="u.raw_tier === 'premium'
                        ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]'
                        : (u.raw_tier === 'pro'
                          ? 'bg-[#0F2438] border-[#1D4E89] text-[#38BDF8]'
                          : 'bg-[#191917] border-[#282824] text-[#C4C7BA]')"
                    >
                      {{ u.tier }}
                    </span>
                  </td>
                  <td class="py-3 px-4">
                    <span
                      class="px-2 py-0.5 rounded-[4px] text-[10px] font-semibold border"
                      :class="u.is_suspended ? 'bg-[#240A0A] border-[#4D1414] text-[#EF4444]' : 'bg-[#191917] border-[#282824] text-[#C4C7BA]'"
                    >
                      {{ u.status }}
                    </span>
                  </td>
                  <td class="py-3 px-4 font-mono text-white tabular-nums">{{ u.pitch_stability }}</td>
                  <td class="py-3 px-4 text-[#C4C7BA] tabular-nums">{{ u.sessions }}</td>
                  <td class="py-3 px-4 text-[#A1A1AA] tabular-nums">{{ u.joined }}</td>
                  <td class="py-3 px-4 text-right">
                    <button
                      type="button"
                      :data-testid="`manage-user-${u.raw_id}`"
                      @click="openRowTierModal(u)"
                      class="h-7 px-3 rounded-[6px] text-[11px] font-medium border cursor-pointer transition-colors"
                      :class="u.is_suspended
                        ? 'bg-[#240A0A] border-[#4D1414] text-[#EF4444] hover:bg-[#EF4444] hover:text-white'
                        : 'bg-[#0D0D0C] border-[#282824] text-white hover:border-[#D5FF40] hover:text-[#D5FF40]'"
                    >
                      {{ u.is_suspended ? 'Buka Suspend' : 'Kelola Tier' }}
                    </button>
                  </td>
                </tr>

                <tr v-if="usersList.length === 0">
                  <td colspan="9" class="py-10 text-center text-[#A1A1AA]">
                    Tidak ada akun vokal yang cocok dengan filter pencarian.
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Bottom Governance Matrix & Pagination Footer (Anchored cleanly at bottom) -->
          <div class="mt-auto">
            <div class="px-5 py-4 border-t border-[#1E1E1B] bg-[#0E0E0D] grid grid-cols-1 md:grid-cols-3 gap-4">
              <div class="rounded-[10px] bg-[#141413] border border-[#242420] p-3.5 space-y-1.5">
                <div class="flex items-center justify-between gap-2">
                  <span class="text-[11px] font-semibold text-white">Tier Free (Standar)</span>
                  <span class="px-2 py-0.5 rounded-[4px] bg-[#191917] border border-[#282824] text-[10px] text-[#A1A1AA] whitespace-nowrap shrink-0">
                    <span class="font-mono tabular-nums">{{ executiveSummary?.counts?.free ?? 0 }}</span> akun
                  </span>
                </div>
                <div class="text-[11px] text-[#8E8E93]">
                  Maksimal {{ Math.round((configData.free_tier_duration_limit || 180) / 60) }} menit per rekaman dan {{ configData.free_tier_daily_drills }} latihan harian.
                </div>
              </div>

              <div class="rounded-[10px] bg-[#141413] border border-[#1D4E89]/50 p-3.5 space-y-1.5">
                <div class="flex items-center justify-between gap-2">
                  <span class="text-[11px] font-semibold text-[#38BDF8]">Tier Pro Vokal</span>
                  <span class="px-2 py-0.5 rounded-[4px] bg-[#0F2438] border border-[#1D4E89] text-[10px] text-[#38BDF8] whitespace-nowrap shrink-0">
                    <span class="font-mono tabular-nums">{{ executiveSummary?.counts?.pro ?? 0 }}</span> akun
                  </span>
                </div>
                <div class="text-[11px] text-[#8E8E93]">
                  Durasi tanpa batas, {{ configData.dsp_algorithm }} (±{{ configData.pitch_tolerance_cents }}c), serta ekspor rapor PDF.
                </div>
              </div>

              <div class="rounded-[10px] bg-[#141413] border border-[#3E520A]/70 p-3.5 space-y-1.5">
                <div class="flex items-center justify-between gap-2">
                  <span class="text-[11px] font-semibold text-[#D5FF40]">Tier Premium Konservatori</span>
                  <span class="px-2 py-0.5 rounded-[4px] bg-[#1A2204] border border-[#3E520A] text-[10px] text-[#D5FF40] whitespace-nowrap shrink-0">
                    <span class="font-mono tabular-nums">{{ executiveSummary?.counts?.premium ?? 0 }}</span> akun
                  </span>
                </div>
                <div class="text-[11px] text-[#8E8E93]">
                  Komparasi audio A/B, ekspor MIDI dan WAV 48kHz, serta kurikulum Maestro AI penuh.
                </div>
              </div>
            </div>

            <div class="px-4 py-3 border-t border-[#242420] bg-[#0D0D0C] flex flex-col sm:flex-row items-center justify-between gap-2 text-[11px] text-[#A1A1AA]">
              <span>
                Menampilkan {{ paginationStart }} - {{ paginationEnd }} dari {{ totalFilteredUsers }} akun vokal (sinkronisasi {{ executiveSummary?.db_engine || 'SQLite' }} aktif)
              </span>
              <div class="flex items-center gap-1">
                <button
                  type="button"
                  :disabled="currentPage <= 1"
                  @click="goToPage(currentPage - 1)"
                  class="w-7 h-7 rounded-[5px] bg-[#141413] border border-[#282824] text-white disabled:opacity-40 cursor-pointer"
                >
                  &lsaquo;
                </button>
                <button
                  v-for="p in totalPages"
                  :key="p"
                  type="button"
                  @click="goToPage(p)"
                  class="w-7 h-7 rounded-[5px] border text-[11px] font-medium cursor-pointer"
                  :class="currentPage === p ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40] font-semibold' : 'bg-[#141413] border-[#282824] text-[#8E8E93] hover:text-white'"
                >
                  {{ p }}
                </button>
                <button
                  type="button"
                  :disabled="currentPage >= totalPages"
                  @click="goToPage(currentPage + 1)"
                  class="w-7 h-7 rounded-[5px] bg-[#141413] border border-[#282824] text-white disabled:opacity-40 cursor-pointer"
                >
                  &rsaquo;
                </button>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- ================================================================== -->
      <!-- SCREEN 11: LAPORAN FINANSIAL & AI TELEMETRY (FR-024)               -->
      <!-- ================================================================== -->
      <section v-else-if="activeTab === 'analytics'" class="flex-1 flex flex-col gap-3.5">
        <!-- Toolbar -->
        <div class="shrink-0 flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3">
          <div class="inline-flex items-center rounded-[8px] bg-[#0D0D0C] border border-[#282824] p-1 gap-1 self-start">
            <button
              v-for="r in rangeOptions"
              :key="r.id"
              type="button"
              @click="changeAnalyticsRange(r.id)"
              class="h-7 px-3 rounded-[6px] text-[11px] font-medium cursor-pointer transition-colors"
              :class="analyticsRange === r.id ? 'bg-[#1A2204] text-[#D5FF40] font-semibold' : 'text-[#8E8E93] hover:text-white'"
            >
              {{ r.label }}
            </button>
          </div>

          <div class="flex items-center gap-2">
            <button
              type="button"
              @click="handleExportAnalyticsCsv"
              class="h-8 px-3 rounded-[7px] bg-[#0D0D0C] border border-[#282824] hover:border-[#D5FF40]/60 text-[11.5px] font-medium text-white flex items-center gap-1.5 cursor-pointer transition-colors"
            >
              <span class="material-symbols-rounded text-[16px]">download</span>
              Unduh CSV
            </button>
            <button
              type="button"
              data-testid="open-global-config-btn"
              @click="showConfigModal = true"
              class="h-8 px-3.5 rounded-[7px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#0F0F0F] text-[11.5px] font-semibold flex items-center gap-1.5 cursor-pointer transition-colors"
            >
              <span>Konfigurasi Parameter Global</span>
              <span class="material-symbols-rounded text-[16px]">settings</span>
            </button>
          </div>
        </div>

        <!-- Financial Metric Strip (4 KPI Cards) -->
        <div class="shrink-0 rounded-[12px] bg-[#111110] border border-[#262622] px-5 py-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 lg:divide-x lg:divide-[#242420]">
          <div class="space-y-1">
            <div class="flex items-center justify-between gap-2">
              <span class="text-[11px] font-medium text-[#A1A1AA]">Omset kotor ({{ analyticsData?.summary?.range_label || '30 Hari' }})</span>
              <span class="px-2 py-0.5 rounded-[4px] bg-[#1A2204] text-[#D5FF40] text-[10px] font-semibold">
                {{ analyticsData?.summary?.delta_label || 'Rp 0' }}
              </span>
            </div>
            <div class="text-xl font-bold text-white font-mono tabular-nums">{{ analyticsData?.summary?.total_revenue || 'Rp 0' }}</div>
            <div class="text-[11px] text-[#A1A1AA]">{{ analyticsData?.summary?.growth_pct_label || '-' }}</div>
          </div>

          <div class="lg:pl-4 space-y-1">
            <div class="flex items-center justify-between gap-2">
              <span class="text-[11px] font-medium text-[#A1A1AA]">Rata-rata Harian</span>
              <span class="px-2 py-0.5 rounded-[4px] bg-[#191917] text-[#C4C7BA] text-[10px] font-semibold">
                {{ analyticsData?.summary?.settled_count ?? 0 }} Settled
              </span>
            </div>
            <div class="text-xl font-bold text-white font-mono tabular-nums">{{ analyticsData?.summary?.daily_average || 'Rp 0' }}</div>
            <div class="text-[11px] text-[#A1A1AA] truncate">{{ analyticsData?.summary?.peak_day_label || '-' }}</div>
          </div>

          <div class="lg:pl-4 space-y-1">
            <div class="flex items-center justify-between gap-2">
              <span class="text-[11px] font-medium text-[#A1A1AA]">Throughput Audio AI</span>
              <span class="px-2 py-0.5 rounded-[4px] bg-[#1A2204] text-[#D5FF40] text-[10px] font-semibold">
                {{ analyticsData?.summary?.avg_pitch_accuracy ?? 0 }}% Akurasi
              </span>
            </div>
            <div class="text-xl font-bold text-white tabular-nums"><span class="font-mono">{{ analyticsData?.summary?.throughput_sessions ?? 0 }}</span> Sesi</div>
            <div class="text-[11px] text-[#A1A1AA]">Rata-rata {{ analyticsData?.summary?.throughput_daily_avg ?? 0 }} sesi/hari</div>
          </div>

          <div class="lg:pl-4 space-y-1">
            <div class="flex items-center justify-between gap-2">
              <span class="text-[11px] font-medium text-[#A1A1AA]">Latensi Analisis Nada</span>
              <span class="px-2 py-0.5 rounded-[4px] bg-[#1A2204] text-[#D5FF40] text-[10px] font-semibold">Terukur Live</span>
            </div>
            <div class="text-xl font-bold text-white tabular-nums">{{ liveTelemetry?.dsp_latency_ms ?? analyticsData?.summary?.dsp_latency_ms ?? 0 }} ms</div>
            <div class="text-[11px] text-[#A1A1AA]">{{ analyticsData?.summary?.dsp_meta_label || 'YIN_v2.4' }}</div>
          </div>
        </div>

        <!-- Main Arena: Full Height Stretched Grid -->
        <div class="flex-1 grid grid-cols-1 lg:grid-cols-[1.62fr_1fr] gap-4 items-stretch">
          <!-- Left Financial Column -->
          <div class="flex flex-col gap-4">
            <!-- Revenue Spline Card (True 1:1 Pixel SVG, No Squash) -->
            <div class="rounded-[12px] bg-[#111110] border border-[#262622] p-5 flex flex-col gap-3">
              <div class="flex items-start justify-between gap-3">
                <div>
                  <h2 class="text-[14px] font-bold text-white">Kurva Tren Omset Platform ({{ analyticsData?.summary?.range_label || '30 Hari' }})</h2>
                  <p class="text-[11px] text-[#A1A1AA]">
                    Agregasi transaksi DOKU Checkout API, rata-rata {{ analyticsData?.summary?.daily_average || 'Rp 0' }} / hari
                  </p>
                </div>
                <span class="px-2.5 py-0.5 rounded-[5px] bg-[#1A2204] border border-[#3E520A] text-[10px] font-semibold text-[#D5FF40] shrink-0">
                  Settlement Terverifikasi
                </span>
              </div>

              <!-- Dynamic 1:1 Pixel SVG Chart Container -->
              <div class="rounded-[10px] bg-[#0D0D0C] border border-[#242420] p-4 flex flex-col gap-2">
                <div class="flex items-center justify-between text-[10.5px] text-[#8E8E93]">
                  <span>Puncak Periode: <strong class="text-white">{{ analyticsData?.peak_callout || '-' }}</strong></span>
                  <span class="text-[#D5FF40]">Maks <span class="font-mono tabular-nums">{{ chartMaxFormatted }}</span></span>
                </div>

                <div class="flex gap-3 items-stretch min-h-[240px]">
                  <!-- Y-Axis Labels -->
                  <div class="w-16 shrink-0 flex flex-col justify-between py-3 text-[10px] font-mono text-[#A1A1AA] text-right">
                    <span>{{ chartMaxCompact }}</span>
                    <span>{{ chartMidCompact }}</span>
                    <span>Rp 0</span>
                  </div>

                  <!-- ResizeObserver 1:1 SVG Canvas -->
                  <div ref="chartBoxRef" class="flex-1 min-w-0 relative">
                    <svg
                      v-if="svgW > 0 && svgH > 0"
                      :viewBox="`0 0 ${svgW} ${svgH}`"
                      class="w-full h-full block overflow-visible"
                    >
                      <defs>
                        <linearGradient id="adminRevGrad" x1="0%" y1="0%" x2="0%" y2="100%">
                          <stop offset="0%" stop-color="#D5FF40" stop-opacity="0.28" />
                          <stop offset="100%" stop-color="#D5FF40" stop-opacity="0.0" />
                        </linearGradient>
                      </defs>
                      <line x1="0" :y1="chartTopPad" :x2="svgW" :y2="chartTopPad" stroke="#242420" stroke-dasharray="4 4" />
                      <line x1="0" :y1="Math.round((chartTopPad + chartBottomY) / 2)" :x2="svgW" :y2="Math.round((chartTopPad + chartBottomY) / 2)" stroke="#242420" stroke-dasharray="4 4" />
                      <line x1="0" :y1="chartBottomY" :x2="svgW" :y2="chartBottomY" stroke="#282824" />
                      <path v-if="chartAreaPath" :d="chartAreaPath" fill="url(#adminRevGrad)" />
                      <path v-if="chartLinePath" :d="chartLinePath" fill="none" stroke="#D5FF40" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" />
                      <circle
                        v-for="(pt, idx) in chartPoints"
                        :key="idx"
                        data-chart-dot="1"
                        :cx="pt.x"
                        :cy="pt.y"
                        r="4.5"
                        fill="#0D0D0C"
                        stroke="#D5FF40"
                        stroke-width="2.2"
                      >
                        <title>{{ pt.label }}: {{ pt.formatted }} ({{ pt.tx_count }} trx)</title>
                      </circle>
                    </svg>
                  </div>
                </div>

                <div
                  class="pl-[76px] grid gap-2 text-[10px] text-[#A1A1AA] text-center pt-1.5 border-t border-[#1E1E1B]"
                  :style="{ gridTemplateColumns: `repeat(${Math.max(1, chartPoints.length)}, minmax(0, 1fr))` }"
                >
                  <span v-for="(pt, idx) in chartPoints" :key="idx" class="truncate">{{ pt.label }}</span>
                </div>
              </div>
            </div>

            <!-- Payment Method Gateway Distribution (4 Structured Channel Cards) -->
            <div class="rounded-[12px] bg-[#111110] border border-[#262622] p-5 space-y-3">
              <div class="flex items-center justify-between gap-2">
                <span class="text-[11px] font-semibold text-[#A1A1AA]">
                  Distribusi Metode Bayar Gateway (DOKU Checkout)
                </span>
                <span class="text-[11px] text-[#8E8E93]">
                  {{ analyticsData?.summary?.settled_count ?? 0 }} transaksi settled pada periode ini
                </span>
              </div>

              <div class="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                <div
                  v-for="ch in gatewayChannels"
                  :key="ch.label"
                  class="rounded-[8px] bg-[#0D0D0C] border border-[#242420] p-3 space-y-2"
                >
                  <div class="flex items-center justify-between gap-1">
                    <span class="text-[11px] font-semibold text-white truncate">{{ ch.label }}</span>
                    <span class="text-[10.5px] font-mono font-semibold tabular-nums" :style="{ color: ch.color }">
                      {{ ch.percentage }}%
                    </span>
                  </div>
                  <div class="w-full h-1.5 rounded-full bg-[#191917] overflow-hidden">
                    <div class="h-full rounded-full transition-[width,left,transform,background-color,border-color] duration-300" :style="{ width: `${ch.percentage}%`, backgroundColor: ch.color }"></div>
                  </div>
                  <div class="text-[10.5px] text-[#8E8E93] tabular-nums">
                    {{ ch.amountFormatted }} ({{ ch.count }} trx)
                  </div>
                </div>
              </div>
            </div>

            <!-- Live Subscription Feed (Fills remaining height to match right column) -->
            <div class="flex-1 min-h-[210px] rounded-[12px] bg-[#111110] border border-[#262622] p-5 flex flex-col justify-between gap-3">
              <div class="space-y-3">
                <div class="flex items-center justify-between gap-2">
                  <span class="text-[11px] font-semibold text-[#A1A1AA]">
                    Transaksi Langganan Terbaru (DOKU Feed)
                  </span>
                  <span class="text-[11px] text-[#8E8E93]">Jurnal finansial tersinkronisasi</span>
                </div>

                <div class="space-y-2 max-h-[260px] overflow-y-auto pr-1">
                  <div
                    v-for="s in (analyticsData?.settlement_stream || [])"
                    :key="s.order_id"
                    class="rounded-[8px] bg-[#0D0D0C] border border-[#242420] px-3.5 py-2.5 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-[11.5px]"
                  >
                    <div class="flex items-center gap-2.5 min-w-0">
                      <span class="tabular-nums text-[#D5FF40] shrink-0">{{ s.order_id }}</span>
                      <span class="text-white font-medium truncate">{{ s.singer }} ({{ s.plan_label }})</span>
                    </div>
                    <div class="flex items-center gap-3 shrink-0">
                      <span class="font-semibold text-white font-mono tabular-nums">{{ s.amount }}</span>
                      <span class="text-[10.5px] text-[#8E8E93]">{{ s.method }}, {{ s.relative_time }}</span>
                      <span
                        class="px-2 py-0.5 rounded-[4px] text-[10px] font-semibold border"
                        :class="s.raw_status === 'settled'
                          ? 'bg-[#1A2204] border-[#3E520A] text-[#D5FF40]'
                          : (s.raw_status === 'failed'
                            ? 'bg-[#240A0A] border-[#4D1414] text-[#EF4444]'
                            : 'bg-[#191917] border-[#282824] text-[#C4C7BA]')"
                      >
                        {{ s.status }}
                      </span>
                    </div>
                  </div>
                  <div v-if="(analyticsData?.settlement_stream || []).length === 0" class="py-8 text-center text-xs text-[#A1A1AA]">
                    Belum ada riwayat transaksi langganan di database.
                  </div>
                </div>
              </div>

              <div class="pt-2.5 border-t border-[#1E1E1B] flex items-center justify-between text-[11px] text-[#A1A1AA]">
                <span>Total {{ (analyticsData?.settlement_stream || []).length }} entri transaksi tercatat</span>
                <span>Verifikasi HMAC-SHA256 Webhook DOKU Aktif</span>
              </div>
            </div>
          </div>

          <!-- Right AI Infrastructure Column -->
          <div class="flex flex-col gap-4">
            <div class="flex-1 rounded-[12px] bg-[#111110] border border-[#262622] p-5 flex flex-col justify-between gap-4">
              <div class="space-y-4">
                <div class="flex items-start justify-between gap-2">
                  <div>
                    <h2 class="text-[14px] font-bold text-white">Infrastruktur Mesin Audio AI dan Pemrosesan Nada</h2>
                    <p class="text-[11px] text-[#A1A1AA]">
                      Pengukuran performa sistem operasi, database, dan pemrosesan nada
                    </p>
                  </div>
                  <span
                    data-testid="live-telemetry-badge"
                    class="px-2.5 py-0.5 rounded-[5px] bg-[#1A2204] border border-[#3E520A] text-[10px] font-semibold text-[#D5FF40] shrink-0 inline-flex items-center gap-1.5"
                  >
                    <span>Live</span>
                    <span class="font-mono tabular-nums">{{ liveTelemetry?.sampled_at || '--:--:--' }}</span>
                  </span>
                </div>

                <!-- 4 Real Subsystem Nodes -->
                <div class="space-y-2">
                  <div class="text-[11px] font-medium text-[#A1A1AA]">
                    Status Komputasi dan Database Sistem
                  </div>
                  <div
                    v-for="node in (liveTelemetry?.nodes || [])"
                    :key="node.name"
                    class="rounded-[8px] bg-[#0D0D0C] border border-[#242420] px-3 py-2.5 flex items-center justify-between gap-3"
                  >
                    <div class="min-w-0">
                      <div class="text-[12px] font-semibold text-white truncate">{{ node.name }}</div>
                      <div class="text-[10.5px] text-[#A1A1AA] truncate">{{ node.meta }}</div>
                    </div>
                    <div class="text-right shrink-0">
                      <div class="text-[11.5px] font-mono font-semibold text-[#D5FF40] tabular-nums">{{ node.metric }}</div>
                      <div class="text-[10px] text-[#8E8E93]">{{ node.status }}</div>
                    </div>
                  </div>
                </div>

                <!-- Real 24-Band Vocal Spectrum Profile (h-36, Studio Proportions) -->
                <div class="space-y-2">
                  <div class="flex items-center justify-between text-[10.5px]">
                    <span class="font-medium text-[#A1A1AA]">
                      Profil Spektrum Formant Rapor Vokal
                    </span>
                    <span class="text-[#D5FF40]"><span class="font-mono tabular-nums">48.000</span> Hz PCM</span>
                  </div>
                  <div class="relative h-36 rounded-[8px] bg-[#0D0D0C] border border-[#242420] p-3 flex items-end justify-between gap-1">
                    <!-- Subtle dB reference lines -->
                    <div class="absolute inset-x-3 top-1/3 border-t border-dashed border-[#242420] pointer-events-none"></div>
                    <div class="absolute inset-x-3 top-2/3 border-t border-dashed border-[#242420] pointer-events-none"></div>

                    <div
                      v-for="band in (liveTelemetry?.spectrum_bands || [])"
                      :key="band.freq_label"
                      :title="`${band.freq_label}: ${band.energy_pct}%`"
                      class="relative z-10 w-full rounded-t-[2px] bg-gradient-to-t from-[#2A3309] via-[#7A9C18] to-[#D5FF40] transition-colors duration-300"
                      :style="{ height: `${band.energy_pct}%` }"
                    ></div>
                  </div>
                  <div class="flex justify-between text-[9.5px] font-mono text-[#A1A1AA]">
                    <span>60Hz</span>
                    <span>250Hz (F0)</span>
                    <span>1kHz</span>
                    <span>4kHz</span>
                    <span>16kHz</span>
                  </div>
                </div>
              </div>

              <!-- Pipeline Metrics -->
              <div class="rounded-[8px] bg-[#0D0D0C] border border-[#242420] p-3 grid grid-cols-3 gap-2 text-center">
                <div>
                  <div class="text-[12.5px] font-bold text-white tabular-nums">
                    {{ liveTelemetry?.fft_resolution_hz ?? 23.4 }} Hz
                  </div>
                  <div class="text-[10px] text-[#A1A1AA]">Resolusi FFT</div>
                </div>
                <div class="border-x border-[#242420]">
                  <div class="text-[12.5px] font-bold text-white tabular-nums">
                    {{ liveTelemetry?.hop_duration_ms ?? 10.7 }} ms
                  </div>
                  <div class="text-[10px] text-[#A1A1AA]">Frame Hop</div>
                </div>
                <div>
                  <div class="text-[12.5px] font-bold text-[#D5FF40] tabular-nums">
                    {{ liveTelemetry?.pending_tx_count ?? 0 }} Pending
                  </div>
                  <div class="text-[10px] text-[#A1A1AA]">Antrean Gateway</div>
                </div>
              </div>
            </div>

            <!-- Global Config Banner (Anchored flush at bottom right) -->
            <div class="shrink-0 rounded-[12px] bg-[#1A2204] border border-[#3E520A] p-5 space-y-3">
              <div class="flex items-center justify-between gap-2">
                <span class="text-[11px] font-semibold text-[#D5FF40]">
                  Parameter Sistem Global
                </span>
                <span class="px-2 py-0.5 rounded-[4px] bg-[#0D0D0C]/70 text-[10px] font-semibold text-white">
                  {{ configData.pitch_tolerance_cents <= 10 ? 'Standar Ketat' : (configData.pitch_tolerance_cents <= 20 ? 'Standar Konservatori' : 'Toleran Pemula') }}
                </span>
              </div>

              <div class="text-base font-bold text-white">
                Toleransi Deviasi Pitch: ±{{ configData.pitch_tolerance_cents }} Cents
              </div>

              <div class="space-y-1 text-[11px] text-[#C4C7BA]">
                <div>
                  Batasan kuota Free tier: {{ Math.round((configData.free_tier_duration_limit || 180) / 60) }} menit per lagu dan {{ configData.free_tier_daily_drills }} latihan harian
                </div>
                <div>
                  Algoritma: {{ configData.dsp_algorithm }} (FFT {{ configData.fft_window_size }} / Hop {{ configData.hop_size || 512 }})
                </div>
              </div>

              <button
                type="button"
                @click="showConfigModal = true"
                class="w-full h-9 rounded-[8px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#0F0F0F] text-xs font-semibold cursor-pointer transition-colors"
              >
                Buka Pengaturan Parameter Global
              </button>
            </div>
          </div>
        </div>
      </section>

      <!-- ================================================================== -->
      <!-- TAB 3: RIWAYAT AUDIT TRAIL (SD-23 / SD-24)                         -->
      <!-- ================================================================== -->
      <section v-else class="flex-1 flex flex-col gap-3.5">
        <div class="shrink-0 rounded-[12px] bg-[#111110] border border-[#262622] px-5 py-4 flex items-center justify-between gap-4">
          <div>
            <h2 class="text-sm font-bold text-white">Log Audit Trail Sistem</h2>
            <p class="text-[11px] text-[#A1A1AA]">
              Catatan permanen setiap penyesuaian tier manual, penangguhan akun, dan perubahan konfigurasi global AI.
            </p>
          </div>
          <button
            type="button"
            @click="loadAuditLogs"
            class="h-8 px-3 rounded-[7px] bg-[#0D0D0C] border border-[#282824] hover:border-[#D5FF40]/60 text-xs text-white cursor-pointer"
          >
            Segarkan Log
          </button>
        </div>

        <div class="flex-1 flex flex-col justify-between rounded-[12px] bg-[#111110] border border-[#262622] overflow-hidden">
          <div class="overflow-x-auto">
            <table class="w-full text-left text-xs border-collapse">
              <thead>
                <tr class="border-b border-[#242420] bg-[#0D0D0C] text-[10.5px] font-semibold text-[#A1A1AA]">
                  <th class="py-2.5 px-4">Waktu</th>
                  <th class="py-2.5 px-4">Administrator</th>
                  <th class="py-2.5 px-4">Target</th>
                  <th class="py-2.5 px-4">Aksi</th>
                  <th class="py-2.5 px-4">Alasan Perubahan</th>
                  <th class="py-2.5 px-4">Ringkasan Perubahan</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-[#1E1E1B]">
                <tr v-for="l in auditLogs" :key="l.id" class="hover:bg-[#161614]">
                  <td class="py-3 px-4 tabular-nums text-[11px] text-[#8E8E93] whitespace-nowrap">{{ l.created_at_formatted || l.created_at }}</td>
                  <td class="py-3 px-4">
                    <div class="font-medium text-white">{{ l.actor_name || `Admin #${l.actor_id}` }}</div>
                    <div class="text-[10.5px] text-[#A1A1AA]">{{ l.actor_email || '-' }}</div>
                  </td>
                  <td class="py-3 px-4 text-[#C4C7BA]">{{ l.target_entity }} #{{ l.target_id }}</td>
                  <td class="py-3 px-4">
                    <span class="px-2 py-0.5 rounded-[4px] text-[10px] font-semibold bg-[#1A2204] border border-[#3E520A] text-[#D5FF40]">
                      {{ l.action }}
                    </span>
                  </td>
                  <td class="py-3 px-4 text-white max-w-xs">{{ l.reason }}</td>
                  <td class="py-3 px-4 text-[11px] text-[#C4C7BA]">
                    {{ summarizeAuditDetails(l.details) }}
                  </td>
                </tr>
                <tr v-if="auditLogs.length === 0">
                  <td colspan="6" class="py-10 text-center text-[#A1A1AA]">Belum ada riwayat audit trail.</td>
                </tr>
              </tbody>
            </table>
          </div>

          <div class="px-4 py-3 border-t border-[#242420] bg-[#0D0D0C] flex items-center justify-between text-[11px] text-[#A1A1AA]">
            <span>Menampilkan {{ auditLogs.length }} entri log audit terbaru</span>
            <span>Log bersifat permanen demi kepatuhan dan integritas sistem</span>
          </div>
        </div>
      </section>
    </template>

    <AdminSuiteModals
      :show-tier-modal="showTierModal"
      :show-config-modal="showConfigModal"
      :selected-user="selectedUser"
      :all-users="usersList"
      :allow-user-switch="allowUserSwitch"
      :config-data="configData"
      :admin-name="adminName"
      @close-tier="showTierModal = false"
      @close-config="showConfigModal = false"
      @switch-user="(u) => { selectedUser = u; }"
      @tier-updated="onTierUpdated"
      @config-updated="onConfigUpdated"
    />

    <StudioBurgerDrawer
      :open="isNavOpen"
      page-title="Panel Administrator"
      page-subtitle="Manajemen pengguna, analitik finansial, dan parameter sistem global."
      @close="isNavOpen = false"
    />
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { api, getStoredUser } from '../api/client';
import AdminSuiteModals from '../components/AdminSuiteModals.vue';
import StudioBurgerDrawer from '../components/StudioBurgerDrawer.vue';
import UserAvatar from '../components/UserAvatar.vue';

const route = useRoute();
const router = useRouter();

const isNavOpen = ref(false);
const accessDenied = ref(false);

const activeTab = ref(['users', 'analytics', 'audit'].includes(route.query.tab) ? String(route.query.tab) : 'users');
const userFilter = ref('All');
const searchQuery = ref('');
const searchInputRef = ref(null);
const currentPage = ref(1);
const pageSize = 12;

const usersList = ref([]);
const totalFilteredUsers = ref(0);
const executiveSummary = ref(null);

const analyticsRange = ref('30d');
const analyticsData = ref(null);
const liveTelemetry = ref(null);
const auditLogs = ref([]);

const configData = reactive({
  pitch_tolerance_cents: 20,
  free_tier_duration_limit: 180,
  free_tier_daily_drills: 5,
  fft_window_size: 2048,
  hop_size: 512,
  dsp_algorithm: 'YIN_v2.4',
});

const feedbackMsg = ref('');
const feedbackError = ref(false);

const showTierModal = ref(false);
const showConfigModal = ref(false);
const selectedUser = ref(null);
const allowUserSwitch = ref(false);

// 1:1 Pixel SVG ResizeObserver State
const chartBoxRef = ref(null);
const svgW = ref(720);
const svgH = ref(240);
const chartTopPad = 18;
const chartBottomY = computed(() => Math.max(80, svgH.value - 18));

let chartObserver = null;
let telemetryTimer = null;

const storedUser = computed(() => getStoredUser());
const adminName = computed(() => storedUser.value?.name || 'Superadmin Konservatori');
const adminInitials = computed(() => {
  const name = adminName.value;
  const parts = name.trim().split(/\s+/);
  if (parts.length >= 2) return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  return name.slice(0, 2).toUpperCase() || 'AD';
});
const adminAvatar = computed(() => storedUser.value?.avatar_url || null);

const rangeOptions = [
  { id: '7d', label: '7 Hari' },
  { id: '30d', label: '30 Hari Terakhir' },
  { id: 'ytd', label: 'Tahun Berjalan' },
];

const userFilterTabs = computed(() => {
  const c = executiveSummary.value?.counts || {};
  return [
    { id: 'All', label: 'Semua', count: c.all ?? totalFilteredUsers.value },
    { id: 'Pro', label: 'Pro Vokal', count: c.pro ?? 0 },
    { id: 'Premium', label: 'Premium', count: c.premium ?? 0 },
    { id: 'Free', label: 'Free', count: c.free ?? 0 },
    { id: 'Suspended', label: 'Suspended', count: c.suspended ?? 0 },
  ];
});

const totalPages = computed(() => Math.max(1, Math.ceil(totalFilteredUsers.value / pageSize)));
const paginationStart = computed(() => (totalFilteredUsers.value === 0 ? 0 : (currentPage.value - 1) * pageSize + 1));
const paginationEnd = computed(() => Math.min(totalFilteredUsers.value, currentPage.value * pageSize));

const chartMaxVal = computed(() => {
  const curve = analyticsData.value?.revenue_curve || [];
  return Math.max(100000, ...curve.map((p) => Number(p.amount || 0)));
});

const chartPoints = computed(() => {
  const curve = analyticsData.value?.revenue_curve || [];
  if (!curve.length || svgW.value <= 0) return [];
  const maxVal = chartMaxVal.value;
  const count = curve.length;
  const padX = 18;
  const usableW = Math.max(40, svgW.value - padX * 2);
  const usableH = Math.max(40, chartBottomY.value - chartTopPad);

  return curve.map((p, idx) => {
    const x = count === 1 ? Math.round(svgW.value / 2) : Math.round(padX + (idx / (count - 1)) * usableW);
    const ratio = Math.min(1, Math.max(0, Number(p.amount || 0) / maxVal));
    const y = Math.round(chartBottomY.value - ratio * usableH);
    return { ...p, x, y };
  });
});

const chartMaxFormatted = computed(() => `Rp ${Math.round(chartMaxVal.value).toLocaleString('id-ID')}`);
const chartMaxCompact = computed(() => compactRp(chartMaxVal.value));
const chartMidCompact = computed(() => compactRp(chartMaxVal.value / 2));

const chartLinePath = computed(() => {
  const pts = chartPoints.value;
  if (!pts.length) return '';
  if (pts.length === 1) return `M ${pts[0].x},${pts[0].y}`;
  let d = `M ${pts[0].x},${pts[0].y}`;
  for (let i = 0; i < pts.length - 1; i++) {
    const p0 = pts[i];
    const p1 = pts[i + 1];
    const cx = Math.round((p0.x + p1.x) / 2);
    d += ` C ${cx},${p0.y} ${cx},${p1.y} ${p1.x},${p1.y}`;
  }
  return d;
});

const chartAreaPath = computed(() => {
  const pts = chartPoints.value;
  if (!pts.length) return '';
  const first = pts[0];
  const last = pts[pts.length - 1];
  return `${chartLinePath.value} L ${last.x},${chartBottomY.value} L ${first.x},${chartBottomY.value} Z`;
});

const gatewayChannels = computed(() => {
  const dist = analyticsData.value?.payment_method_distribution || [];
  const findByKeys = (keys) => {
    let count = 0;
    let amount = 0;
    let percentage = 0;
    for (const pm of dist) {
      const m = String(pm.method || '').toLowerCase();
      if (keys.some((k) => m.includes(k))) {
        count += Number(pm.count || 0);
        amount += Number(pm.amount || 0);
        percentage += Number(pm.percentage || 0);
      }
    }
    return {
      count,
      percentage: Math.round(percentage * 10) / 10,
      amountFormatted: compactRp(amount),
    };
  };

  return [
    { label: 'QRIS Dinamis', color: '#D5FF40', ...findByKeys(['qris']) },
    { label: 'BCA Virtual Account', color: '#38BDF8', ...findByKeys(['bca']) },
    { label: 'Mandiri / BNI VA', color: '#A855F7', ...findByKeys(['mandiri', 'bni', 'bri']) },
    { label: 'GoPay / E-Wallet', color: '#22C55E', ...findByKeys(['gopay', 'wallet', 'ovo', 'dana', 'shopeepay']) },
  ];
});

function compactRp(val) {
  const v = Number(val || 0);
  if (v >= 1_000_000) return `Rp ${(v / 1_000_000).toFixed(2)}M`;
  if (v >= 1_000) return `Rp ${Math.round(v / 1_000)}rb`;
  return `Rp ${Math.round(v)}`;
}

function formatNum(val) {
  return Number(val || 0).toLocaleString('id-ID');
}

function summarizeAuditDetails(details) {
  if (!details) return '-';
  if (details.old_tier && details.new_tier) {
    const cap = (v) => String(v).charAt(0).toUpperCase() + String(v).slice(1).toLowerCase();
    return `${cap(details.old_tier)} -> ${cap(details.new_tier)} (${details.duration_mode || '30d'})`;
  }
  if (details.new_suspended !== undefined) {
    return details.new_suspended ? 'Akun ditangguhkan' : 'Akun diaktifkan kembali';
  }
  if (details.old_role && details.new_role) {
    return `${details.old_role} -> ${details.new_role}`;
  }
  if (details.old && details.new) {
    return `Toleransi: ±${details.old.pitch_tolerance_cents}c -> ±${details.new.pitch_tolerance_cents}c, FFT ${details.new.fft_window_size}`;
  }
  return JSON.stringify(details);
}

function attachChartObserver() {
  if (chartObserver) {
    chartObserver.disconnect();
    chartObserver = null;
  }
  if (activeTab.value !== 'analytics' || !chartBoxRef.value) return;
  const updateSize = () => {
    if (!chartBoxRef.value) return;
    const rect = chartBoxRef.value.getBoundingClientRect();
    if (rect.width > 40 && rect.height > 40) {
      svgW.value = Math.round(rect.width);
      svgH.value = Math.round(rect.height);
    }
  };
  updateSize();
  chartObserver = new ResizeObserver(updateSize);
  chartObserver.observe(chartBoxRef.value);
}

function startTelemetryPolling() {
  stopTelemetryPolling();
  if (activeTab.value !== 'analytics' || accessDenied.value) return;
  telemetryTimer = setInterval(async () => {
    if (activeTab.value !== 'analytics' || accessDenied.value) return;
    try {
      const tel = await api.getAdminTelemetry();
      liveTelemetry.value = tel;
    } catch {}
  }, 2500);
}

function stopTelemetryPolling() {
  if (telemetryTimer) {
    clearInterval(telemetryTimer);
    telemetryTimer = null;
  }
}

function switchTab(tab) {
  activeTab.value = tab;
  router.replace({ query: tab === 'users' ? {} : { tab } });
}

watch(
  () => route.query.tab,
  (t) => {
    if (['users', 'analytics', 'audit'].includes(t)) {
      activeTab.value = String(t);
    } else if (!t) {
      activeTab.value = 'users';
    }
  }
);

watch(activeTab, async (tab) => {
  if (tab === 'analytics') {
    await nextTick();
    attachChartObserver();
    startTelemetryPolling();
  } else {
    stopTelemetryPolling();
    if (chartObserver) chartObserver.disconnect();
  }
});

async function loadUsers() {
  try {
    const params = {
      limit: pageSize,
      offset: (currentPage.value - 1) * pageSize,
    };
    if (userFilter.value !== 'All') {
      if (userFilter.value === 'Suspended') params.status = 'suspended';
      else params.tier = userFilter.value.toLowerCase();
    }
    if (searchQuery.value.trim()) {
      params.query = searchQuery.value.trim();
    }
    const res = await api.getAdminUsers(params);
    usersList.value = res.users || [];
    totalFilteredUsers.value = res.total || 0;
    executiveSummary.value = res.executive_summary || null;
    accessDenied.value = false;
  } catch (err) {
    if (err.status === 403) {
      accessDenied.value = true;
      stopTelemetryPolling();
      return;
    }
    feedbackMsg.value = `Gagal memuat pengguna: ${err.message}`;
    feedbackError.value = true;
  }
}

async function loadAnalytics() {
  try {
    const res = await api.getAdminAnalytics(analyticsRange.value);
    analyticsData.value = res;
    if (res?.compute_telemetry) {
      liveTelemetry.value = res.compute_telemetry;
    }
    if (res?.global_config) {
      Object.assign(configData, res.global_config);
    }
    if (activeTab.value === 'analytics') {
      await nextTick();
      attachChartObserver();
    }
  } catch (err) {
    if (err.status === 403) {
      accessDenied.value = true;
      stopTelemetryPolling();
    }
  }
}

async function loadConfig() {
  try {
    const cfg = await api.getAdminConfig();
    Object.assign(configData, cfg);
  } catch (err) {
    if (err.status === 403) accessDenied.value = true;
  }
}

async function loadAuditLogs() {
  try {
    auditLogs.value = await api.getAdminAuditLogs(50);
  } catch (err) {
    if (err.status === 403) accessDenied.value = true;
  }
}

function refreshAll() {
  loadUsers();
  loadAnalytics();
  loadConfig();
  loadAuditLogs();
}

function applyUserFilter(filter) {
  userFilter.value = filter;
  currentPage.value = 1;
  loadUsers();
}

function goToPage(page) {
  if (page < 1 || page > totalPages.value) return;
  currentPage.value = page;
  loadUsers();
}

let searchDebounce = null;
function onSearchInput() {
  clearTimeout(searchDebounce);
  searchDebounce = setTimeout(() => {
    currentPage.value = 1;
    loadUsers();
  }, 250);
}

function changeAnalyticsRange(rk) {
  analyticsRange.value = rk;
  loadAnalytics();
}

function openRowTierModal(u) {
  selectedUser.value = u;
  allowUserSwitch.value = false;
  showTierModal.value = true;
}

function openToolbarTierModal() {
  selectedUser.value = usersList.value[0] || null;
  allowUserSwitch.value = true;
  showTierModal.value = true;
}

function onTierUpdated(msg) {
  feedbackMsg.value = msg;
  feedbackError.value = false;
  refreshAll();
}

function onConfigUpdated(msg) {
  feedbackMsg.value = msg;
  feedbackError.value = false;
  refreshAll();
}

async function handleExportUsersCsv() {
  try {
    const params = {};
    if (userFilter.value !== 'All') {
      if (userFilter.value === 'Suspended') params.status = 'suspended';
      else params.tier = userFilter.value.toLowerCase();
    }
    if (searchQuery.value.trim()) params.query = searchQuery.value.trim();
    await api.downloadAdminUsersCsv(params);
  } catch (err) {
    feedbackMsg.value = err.message;
    feedbackError.value = true;
  }
}

async function handleExportAnalyticsCsv() {
  try {
    await api.downloadAdminAnalyticsCsv(analyticsRange.value);
  } catch (err) {
    feedbackMsg.value = err.message;
    feedbackError.value = true;
  }
}

function onKeyDown(e) {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    if (activeTab.value !== 'users') {
      switchTab('users');
    }
    setTimeout(() => searchInputRef.value?.focus(), 40);
  }
}

onMounted(async () => {
  refreshAll();
  window.addEventListener('keydown', onKeyDown);
  if (activeTab.value === 'analytics') {
    await nextTick();
    attachChartObserver();
    startTelemetryPolling();
  }
});

onUnmounted(() => {
  window.removeEventListener('keydown', onKeyDown);
  stopTelemetryPolling();
  if (chartObserver) chartObserver.disconnect();
});
</script>
