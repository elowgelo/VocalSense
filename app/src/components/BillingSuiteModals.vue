<template>
  <Teleport to="body">
    <div
      v-if="visible"
      role="dialog"
      aria-modal="true"
      class="fixed inset-0 z-[90] bg-[#050504]/90 backdrop-blur-md flex items-center justify-center p-4 sm:p-6 lg:p-10 overflow-y-auto font-['Poppins'] text-white"
      @click.self="handleBackdropClick"
    >
      <!-- STEP 1: Pilihan Paket Langganan -->
      <div
        v-if="step === 'pricing'"
        class="w-full max-w-[1220px] rounded-[20px] bg-[#0F100E] border border-white/[0.09] shadow-[0_32px_96px_rgba(0,0,0,0.92),inset_0_1px_0_rgba(255,255,255,0.06)] overflow-hidden flex flex-col"
      >
        <!-- Top Utility Bar -->
        <div class="px-6 sm:px-9 py-5 border-b border-white/[0.08] flex flex-wrap items-center justify-between gap-4">
          <div class="flex items-center gap-3.5">
            <img src="/favicon.svg" alt="VocalSense" class="w-7 h-7 object-contain" />
            <div class="h-4 w-px bg-white/[0.12]"></div>
            <span class="font-mono text-[11px] uppercase tracking-[0.14em] text-[#A1A1AA]">
              01 / Kapasitas Studio
            </span>
          </div>

          <div class="flex items-center gap-3">
            <div class="inline-flex items-center p-1 rounded-[10px] bg-[#090A08] border border-white/[0.08]">
              <button
                type="button"
                @click="billingCycle = 'monthly'"
                class="min-h-[36px] px-4 rounded-[7px] text-[12px] font-medium transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
                :class="billingCycle === 'monthly' ? 'bg-white/[0.08] text-white' : 'text-[#8E8E93] hover:text-white'"
              >
                Bulanan
              </button>
              <button
                type="button"
                @click="billingCycle = 'yearly'"
                class="min-h-[36px] px-4 rounded-[7px] text-[12px] font-semibold transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
                :class="billingCycle === 'yearly' ? 'bg-[#D5FF40] text-[#0B0C0A]' : 'text-[#D5FF40] hover:text-white'"
              >
                Tahunan (Hemat 25%)
              </button>
            </div>

            <button
              type="button"
              @click="closeModal"
              aria-label="Tutup dialog"
              class="h-11 w-11 rounded-[10px] border border-white/[0.08] hover:border-white/25 text-[#A1A1AA] hover:text-white flex items-center justify-center transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
            >
              <span class="material-symbols-rounded text-[20px]">close</span>
            </button>
          </div>
        </div>

        <!-- Unified 3-Column Architectural Pricing Grid -->
        <div class="grid grid-cols-1 md:grid-cols-3 divide-y md:divide-y-0 md:divide-x divide-white/[0.08]">
          <div
            v-for="card in displayedPricingCards"
            :key="card.id"
            class="relative p-7 sm:p-8 flex flex-col justify-between gap-7"
            :class="card.recommended ? 'bg-[radial-gradient(ellipse_at_top,rgba(213,255,64,0.08),transparent_60%)]' : ''"
          >
            <div
              v-if="card.recommended"
              class="absolute top-0 inset-x-0 h-[2px] bg-[#D5FF40]"
            ></div>

            <div class="flex flex-col gap-6">
              <div class="flex items-center justify-between gap-2">
                <span class="text-[15px] font-semibold text-white">{{ card.name }}</span>
                <span
                  v-if="card.recommended"
                  class="font-mono text-[10px] uppercase tracking-[0.14em] text-[#D5FF40]"
                >
                  Populer
                </span>
              </div>

              <div>
                <div class="text-[36px] font-bold tracking-tight text-white leading-none tabular-nums">
                  {{ card.price === 0 ? 'Rp 0' : `Rp ${formatIDR(card.displayMonthlyPrice)}` }}
                </div>
                <div class="text-[12px] text-[#8E8E93] mt-2">
                  {{ card.price === 0 ? 'Gratis selamanya' : (billingCycle === 'yearly' ? `Ditagih Rp ${formatIDR(card.price)} per tahun` : card.billing_period) }}
                </div>
              </div>

              <div class="border-y border-white/[0.08] py-4 flex flex-col gap-1">
                <span class="font-mono text-[10px] uppercase tracking-[0.12em] text-[#8E8E93]">
                  Durasi Rekaman
                </span>
                <span class="text-[14px] font-semibold" :class="card.recommended ? 'text-[#D5FF40]' : 'text-white'">
                  {{ card.quotaLabel }}
                </span>
                <span class="text-[11.5px] text-[#A1A1AA]">{{ card.quotaSub }}</span>
              </div>

              <ul class="flex flex-col gap-2.5 text-[12.5px] text-[#C8C8C4]">
                <li v-for="feat in card.features" :key="feat" class="flex items-start gap-2.5 leading-snug">
                  <span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
                  <span>{{ feat }}</span>
                </li>
              </ul>
            </div>

            <button
              type="button"
              :disabled="isCurrentTier(card.tier)"
              @click="selectPlan(card)"
              class="h-11 w-full rounded-[10px] text-[13px] font-semibold flex items-center justify-center transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
              :class="isCurrentTier(card.tier)
                ? 'bg-white/[0.04] border border-white/[0.08] text-[#8E8E93] cursor-default'
                : (card.recommended
                  ? 'bg-[#D5FF40] hover:bg-[#c8f230] text-[#0B0C0A] cursor-pointer'
                  : 'bg-transparent border border-white/[0.14] hover:border-[#D5FF40] hover:text-[#D5FF40] text-white cursor-pointer')"
            >
              {{ isCurrentTier(card.tier) ? 'Paket Aktif' : `Pilih ${card.name}` }}
            </button>
          </div>
        </div>

        <!-- Footer Strip -->
        <div class="px-6 sm:px-9 py-4 border-t border-white/[0.08] bg-[#0A0B09] flex flex-wrap items-center justify-between gap-3 text-[11.5px] text-[#8E8E93]">
          <span>Pembayaran diproses aman melalui DOKU Checkout (Virtual Account, E-Wallet, Gerai Retail, dan QRIS).</span>
          <span class="font-mono text-[11px] text-[#A1A1AA]">PPN 11% dihitung saat checkout</span>
        </div>
      </div>

      <!-- STEP 2: Pilih Metode Pembayaran (Split Architectural Sheet) -->
      <div
        v-else-if="step === 'method'"
        class="w-full max-w-[1220px] rounded-[20px] bg-[#0F100E] border border-white/[0.09] shadow-[0_32px_96px_rgba(0,0,0,0.92),inset_0_1px_0_rgba(255,255,255,0.06)] overflow-hidden flex flex-col"
      >
        <!-- Top Utility Bar -->
        <div class="px-6 sm:px-9 py-4 border-b border-white/[0.08] flex items-center justify-between gap-4">
          <div class="flex items-center gap-3.5">
            <img src="/favicon.svg" alt="VocalSense" class="w-7 h-7 object-contain" />
            <div class="h-4 w-px bg-white/[0.12]"></div>
            <div class="flex items-center gap-2 font-mono text-[11px] uppercase tracking-[0.14em]">
              <button
                type="button"
                @click="step = 'pricing'"
                class="text-[#8E8E93] hover:text-white transition-colors cursor-pointer"
              >
                01 Paket
              </button>
              <span class="text-white/20">/</span>
              <span class="text-[#D5FF40]">02 Pembayaran</span>
              <span class="text-white/20 hidden sm:inline">/</span>
              <span class="text-[#6E6E73] hidden sm:inline">03 Konfirmasi</span>
            </div>
          </div>

          <button
            type="button"
            @click="closeModal"
            aria-label="Tutup dialog"
            class="h-11 px-3.5 rounded-[10px] border border-white/[0.08] hover:border-white/25 text-[12px] text-[#A1A1AA] hover:text-white flex items-center gap-1.5 transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
          >
            <span>Tutup</span>
            <span class="material-symbols-rounded text-[18px]">close</span>
          </button>
        </div>

        <!-- 2-Column Split Body -->
        <div class="grid grid-cols-1 lg:grid-cols-[1.35fr_1fr]">
          <!-- Left: Channel Selection -->
          <div class="p-6 sm:p-9 lg:p-10 flex flex-col gap-6">
            <div>
              <h2 class="text-[24px] sm:text-[26px] font-bold tracking-tight text-white">
                Pilih Metode Pembayaran
              </h2>
              <p class="text-[13px] text-[#A1A1AA] mt-1">
                Semua transaksi diverifikasi langsung melalui gerbang resmi DOKU Checkout.
              </p>
            </div>

            <div
              v-if="errorMsg"
              class="border-l-2 border-[#EF4444] bg-[#EF4444]/[0.08] px-4 py-3 text-[12.5px] text-[#FCA5A5]"
            >
              {{ errorMsg }}
            </div>

            <!-- Hairline Channel List (No Nested Box-in-Box) -->
            <div class="border-y border-white/[0.08] divide-y divide-white/[0.08]">
              <div
                v-for="ch in paymentChannels"
                :key="ch.id"
                class="relative transition-colors"
                :class="selectedChannel === ch.id ? 'bg-white/[0.03]' : 'hover:bg-white/[0.015]'"
              >
                <div
                  v-if="selectedChannel === ch.id"
                  class="absolute left-0 top-0 bottom-0 w-[3px] bg-[#D5FF40]"
                ></div>

                <button
                  type="button"
                  @click="selectedChannel = ch.id"
                  class="w-full text-left px-4 sm:px-5 py-4.5 min-h-[68px] flex items-center justify-between gap-4 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-[#D5FF40]"
                >
                  <div class="flex items-start gap-4 min-w-0">
                    <span
                      class="material-symbols-rounded text-[22px] mt-0.5 shrink-0 transition-colors"
                      :class="selectedChannel === ch.id ? 'text-[#D5FF40]' : 'text-[#8E8E93]'"
                    >
                      {{ ch.icon }}
                    </span>
                    <div class="min-w-0">
                      <div class="flex flex-wrap items-center gap-2.5">
                        <span class="text-[14px] font-semibold text-white">{{ ch.title }}</span>
                        <span
                          v-if="ch.tag"
                          class="font-mono text-[10px] uppercase tracking-[0.12em] text-[#D5FF40]"
                        >
                          {{ ch.tag }}
                        </span>
                      </div>
                      <p class="text-[12px] text-[#8E8E93] mt-0.5 leading-relaxed">
                        {{ ch.subtitle }}
                      </p>
                    </div>
                  </div>

                  <!-- Precision Radio Indicator -->
                  <span
                    class="w-4 h-4 rounded-full border flex items-center justify-center shrink-0 transition-colors"
                    :class="selectedChannel === ch.id ? 'border-[#D5FF40]' : 'border-white/25'"
                  >
                    <span
                      v-if="selectedChannel === ch.id"
                      class="w-2 h-2 rounded-full bg-[#D5FF40]"
                    ></span>
                  </span>
                </button>

                <!-- Inline Bank Selector for Virtual Account -->
                <div
                  v-if="ch.id === 'Virtual Account' && selectedChannel === 'Virtual Account'"
                  class="px-4 sm:px-5 pb-5 pl-[54px] sm:pl-[58px] flex flex-wrap gap-2"
                >
                  <button
                    v-for="b in availableBanks"
                    :key="b"
                    type="button"
                    @click="selectedBank = b"
                    class="min-h-[36px] px-3.5 rounded-[8px] text-[12px] font-medium border transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
                    :class="selectedBank === b
                      ? 'bg-[#D5FF40] border-[#D5FF40] text-[#0B0C0A] font-semibold'
                      : 'bg-transparent border-white/[0.12] text-[#C8C8C4] hover:border-white/35'"
                  >
                    {{ b }}
                  </button>
                </div>
              </div>
            </div>

            <div class="flex items-center justify-between gap-4 text-[11.5px] text-[#8E8E93] pt-1">
              <span>Ingin ubah durasi atau tier?</span>
              <button
                type="button"
                @click="step = 'pricing'"
                class="min-h-[44px] text-[#D5FF40] hover:underline font-medium cursor-pointer"
              >
                Kembali ke Pilihan Paket
              </button>
            </div>
          </div>

          <!-- Right: Editorial Dark Ledger -->
          <div class="bg-[#0A0B09] border-t lg:border-t-0 lg:border-l border-white/[0.08] p-6 sm:p-9 lg:p-10 flex flex-col justify-between gap-8">
            <div class="flex flex-col gap-6">
              <div>
                <span class="font-mono text-[10.5px] uppercase tracking-[0.16em] text-[#8E8E93]">
                  Ringkasan Tagihan
                </span>
                <div class="mt-2 flex items-baseline justify-between gap-3">
                  <h3 class="text-[18px] font-bold text-white">
                    VocalSense {{ selectedPlan?.name }}
                  </h3>
                  <span class="font-mono text-[12px] text-[#D5FF40] shrink-0">
                    {{ billingCycle === 'yearly' ? '12 Bulan' : '1 Bulan' }}
                  </span>
                </div>
                <p class="text-[12px] text-[#8E8E93] mt-1">
                  Kuota rekam {{ selectedPlan?.quota_seconds || 300 }} detik per take dan akses penuh fitur tier ini.
                </p>
              </div>

              <!-- Hairline Cost Ledger -->
              <div class="border-y border-white/[0.08] py-4 flex flex-col gap-2.5 text-[13px]">
                <div class="flex justify-between">
                  <span class="text-[#8E8E93]">Subtotal layanan</span>
                  <span class="text-white tabular-nums">Rp {{ formatIDR(orderPricing.subtotal) }}</span>
                </div>
                <div v-if="orderPricing.discount > 0" class="flex justify-between">
                  <span class="text-[#D5FF40]">Diskon ({{ appliedPromo.promo_code }})</span>
                  <span class="text-[#D5FF40] tabular-nums">-Rp {{ formatIDR(orderPricing.discount) }}</span>
                </div>
                <div class="flex justify-between">
                  <span class="text-[#8E8E93]">PPN 11%</span>
                  <span class="text-white tabular-nums">Rp {{ formatIDR(orderPricing.tax) }}</span>
                </div>
                <div class="flex justify-between">
                  <span class="text-[#8E8E93]">Biaya platform</span>
                  <span class="text-[#C8C8C4]">Gratis</span>
                </div>
              </div>

              <!-- Oversized Tabular Total -->
              <div class="flex items-end justify-between gap-4">
                <div>
                  <span class="font-mono text-[10.5px] uppercase tracking-[0.14em] text-[#8E8E93]">
                    Total Dibayar
                  </span>
                  <div class="text-[11px] text-[#6E6E73] mt-0.5">Termasuk PPN 11%</div>
                </div>
                <div class="text-[32px] sm:text-[36px] font-bold tracking-tight text-[#D5FF40] leading-none tabular-nums">
                  Rp {{ formatIDR(orderPricing.total) }}
                </div>
              </div>

              <!-- Clean Underline Promo Field -->
              <div class="flex flex-col gap-1.5">
                <div class="flex items-center gap-3 border-b border-white/[0.14] focus-within:border-[#D5FF40] transition-colors py-1">
                  <input
                    v-model="promoInput"
                    type="text"
                    placeholder="Kode promo (opsional)"
                    aria-label="Kode promo"
                    class="w-full min-h-[40px] bg-transparent text-[12.5px] text-white placeholder:text-[#6E6E73] outline-none uppercase font-mono tracking-wider"
                  />
                  <button
                    type="button"
                    :disabled="promoBusy || !promoInput.trim()"
                    @click="applyPromoCode"
                    class="min-h-[40px] px-2 text-[12px] font-semibold text-[#D5FF40] hover:text-white disabled:opacity-35 cursor-pointer shrink-0 transition-colors"
                  >
                    {{ promoBusy ? 'Cek...' : 'Terapkan' }}
                  </button>
                </div>
                <span v-if="promoMsg" class="text-[11.5px]" :class="promoError ? 'text-[#FCA5A5]' : 'text-[#D5FF40]'">
                  {{ promoMsg }}
                </span>
              </div>
            </div>

            <!-- Primary CTA -->
            <div class="flex flex-col gap-3">
              <button
                type="button"
                :disabled="checkoutBusy"
                @click="proceedCheckout"
                class="h-12 w-full rounded-[10px] bg-[#D5FF40] hover:bg-[#c8f230] disabled:opacity-60 text-[#0B0C0A] text-[13.5px] font-semibold flex items-center justify-center gap-2 cursor-pointer transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
              >
                <span>
                  {{ checkoutBusy ? 'Membuat Sesi DOKU...' : `Lanjutkan ke DOKU (${selectedChannelLabel})` }}
                </span>
                <span v-if="!checkoutBusy" class="material-symbols-rounded text-[18px]">arrow_forward</span>
              </button>
              <p class="text-[11px] text-[#6E6E73] text-center">
                Halaman pembayaran resmi DOKU akan terbuka di tab baru.
              </p>
            </div>
          </div>
        </div>
      </div>

      <!-- STEP 3: Selesaikan Pembayaran via DOKU (Editorial Split Stage) -->
      <div
        v-else-if="step === 'qris' && activeTx"
        class="w-full max-w-[1160px] rounded-[20px] bg-[#0F100E] border border-white/[0.09] shadow-[0_32px_96px_rgba(0,0,0,0.92),inset_0_1px_0_rgba(255,255,255,0.06)] overflow-hidden flex flex-col"
      >
        <!-- Top Bar with Live Remaining Progress -->
        <div class="relative px-6 sm:px-9 py-4 border-b border-white/[0.08] flex flex-wrap items-center justify-between gap-4">
          <div class="flex items-center gap-3.5">
            <img src="/favicon.svg" alt="VocalSense" class="w-7 h-7 object-contain" />
            <div class="h-4 w-px bg-white/[0.12]"></div>
            <span class="font-mono text-[11px] uppercase tracking-[0.14em] text-[#D5FF40]">
              DOKU Checkout
            </span>
            <span class="font-mono text-[10.5px] uppercase tracking-[0.12em] text-[#8E8E93]">
              {{ activeTx.is_production ? 'Live' : 'Sandbox' }}
            </span>
          </div>

          <div class="flex items-center gap-4">
            <div class="flex items-center gap-2 font-mono text-[12px] text-[#FBBF24] tabular-nums">
              <span class="material-symbols-rounded text-[16px]">schedule</span>
              <span>Sisa waktu {{ formattedCountdown }}</span>
            </div>
            <button
              type="button"
              @click="cancelActivePayment"
              class="min-h-[40px] px-3 rounded-[8px] border border-white/[0.1] hover:border-[#EF4444]/60 text-[12px] text-[#A1A1AA] hover:text-[#FCA5A5] transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
            >
              Batalkan
            </button>
          </div>

          <!-- Hairline Countdown Progress Rail -->
          <div class="absolute bottom-0 left-0 right-0 h-[2px] bg-white/[0.05]">
            <div
              class="h-full bg-[#D5FF40] transition-[width] duration-1000 ease-linear"
              :style="{ width: `${countdownProgressPct}%` }"
            ></div>
          </div>
        </div>

        <!-- 2-Column Split Stage -->
        <div class="grid grid-cols-1 lg:grid-cols-[1.2fr_1fr]">
          <!-- Left: Payment Ticket & Actions -->
          <div class="relative p-7 sm:p-10 flex flex-col justify-between gap-8 bg-[radial-gradient(ellipse_at_top_left,rgba(213,255,64,0.06),transparent_55%)]">
            <div class="flex flex-col gap-7">
              <div>
                <span class="font-mono text-[10.5px] uppercase tracking-[0.16em] text-[#8E8E93]">
                  Total Tagihan
                </span>
                <div class="mt-2 text-[42px] sm:text-[50px] font-bold tracking-tight text-white leading-none tabular-nums">
                  Rp {{ formatIDR(activeTx.amount) }}
                </div>
                <p class="text-[12.5px] text-[#A1A1AA] mt-2.5">
                  Selesaikan pembayaran pada halaman resmi DOKU untuk langsung mengaktifkan paket Anda.
                </p>
              </div>

              <!-- Hairline Transaction Details -->
              <div class="border-y border-white/[0.08] divide-y divide-white/[0.07] text-[13px]">
                <div class="py-3 flex items-center justify-between gap-4">
                  <span class="text-[#8E8E93]">Paket</span>
                  <span class="font-semibold text-white">{{ activeTx.plan_name }}</span>
                </div>
                <div class="py-3 flex items-center justify-between gap-4">
                  <span class="text-[#8E8E93]">Referensi Order</span>
                  <div class="flex items-center gap-2">
                    <span class="font-mono text-[12px] text-[#E4E4E7]">{{ activeTx.order_id }}</span>
                    <button
                      type="button"
                      @click="copyOrderId"
                      class="h-8 px-2 rounded-[6px] border border-white/[0.1] hover:border-[#D5FF40] text-[11px] font-mono text-[#A1A1AA] hover:text-[#D5FF40] transition-colors cursor-pointer"
                    >
                      {{ copiedOrder ? 'Disalin' : 'Salin' }}
                    </button>
                  </div>
                </div>
                <div class="py-3 flex items-center justify-between gap-4">
                  <span class="text-[#8E8E93]">Saluran Dipilih</span>
                  <span class="font-medium text-white">{{ activeTx.payment_method }}</span>
                </div>
              </div>

              <div
                v-if="statusNotice"
                class="border-l-2 border-[#FBBF24] bg-[#FBBF24]/[0.07] px-4 py-3 text-[12px] text-[#FDE68A]"
              >
                {{ statusNotice }}
              </div>
            </div>

            <!-- Action Controls -->
            <div class="flex flex-col gap-3">
              <a
                v-if="activeTx.payment_url"
                :href="activeTx.payment_url"
                target="_blank"
                rel="noopener noreferrer"
                class="h-12 w-full rounded-[10px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#0B0C0A] text-[14px] font-semibold flex items-center justify-center gap-2 transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
              >
                <span>Buka Halaman Pembayaran DOKU</span>
                <span class="material-symbols-rounded text-[19px]">open_in_new</span>
              </a>
              <div
                v-else
                class="border-l-2 border-[#FBBF24] bg-[#FBBF24]/[0.08] px-4 py-3 text-[12px] text-[#FDE68A]"
              >
                Kredensial <code class="font-mono">DOKU_CLIENT_ID</code> dan <code class="font-mono">DOKU_SECRET_KEY</code> belum aktif di <code class="font-mono">.env</code>.
              </div>

              <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <button
                  type="button"
                  :disabled="checkingStatus"
                  @click="checkTransactionNow(true)"
                  class="h-11 rounded-[10px] border border-white/[0.16] hover:border-[#D5FF40] hover:text-[#D5FF40] disabled:opacity-50 text-white text-[13px] font-medium flex items-center justify-center gap-2 transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
                >
                  <span class="material-symbols-rounded text-[17px]">refresh</span>
                  <span>{{ checkingStatus ? 'Memeriksa DOKU...' : 'Cek Status Sekarang' }}</span>
                </button>

                <button
                  type="button"
                  @click="step = 'method'"
                  class="h-11 rounded-[10px] border border-white/[0.08] hover:border-white/25 text-[#C8C8C4] hover:text-white text-[13px] font-medium flex items-center justify-center transition-colors cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#D5FF40]"
                >
                  Ganti Metode Pembayaran
                </button>
              </div>
            </div>
          </div>

          <!-- Right: Editorial Atmospheric Visual + Hairline Flow -->
          <div class="relative min-h-[340px] bg-[#080908] border-t lg:border-t-0 lg:border-l border-white/[0.08] p-7 sm:p-10 flex flex-col justify-between overflow-hidden">
            <img
              src="/visual-daw-export.jpg"
              alt=""
              aria-hidden="true"
              class="absolute inset-0 w-full h-full object-cover opacity-30 mix-blend-luminosity pointer-events-none select-none"
            />
            <div class="absolute inset-0 bg-gradient-to-b from-[#080908]/65 via-[#080908]/88 to-[#080908] pointer-events-none"></div>

            <div class="relative z-10 flex items-center justify-between gap-2">
              <span class="font-mono text-[10.5px] uppercase tracking-[0.16em] text-[#A1A1AA]">
                Alur Verifikasi
              </span>
              <span class="font-mono text-[10.5px] text-[#D5FF40]">
                Sinkronisasi 5 dtk
              </span>
            </div>

            <div class="relative z-10 mt-10 flex flex-col divide-y divide-white/[0.09]">
              <div
                v-for="(item, idx) in paymentFlowLines"
                :key="item.title"
                class="py-4 first:pt-0 last:pb-0 grid grid-cols-[28px_1fr] gap-3 items-baseline"
              >
                <span class="font-mono text-[11px] text-[#D5FF40]">0{{ idx + 1 }}</span>
                <div>
                  <div class="text-[13px] font-semibold text-white">{{ item.title }}</div>
                  <p class="text-[12px] text-[#A1A1AA] mt-0.5 leading-relaxed">{{ item.desc }}</p>
                </div>
              </div>
            </div>

            <div class="relative z-10 mt-8 pt-4 border-t border-white/[0.08] flex items-center gap-2.5 text-[11.5px] text-[#8E8E93]">
              <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span>
              <span>Status pembayaran dipantau otomatis tanpa perlu muat ulang halaman.</span>
            </div>
          </div>
        </div>
      </div>

      <!-- STEP 4: Pembayaran Berhasil (Editorial Receipt) -->
      <div
        v-else-if="step === 'success' && activeTx"
        class="w-full max-w-[920px] rounded-[20px] bg-[#0F100E] border border-white/[0.09] shadow-[0_32px_96px_rgba(0,0,0,0.92),inset_0_1px_0_rgba(255,255,255,0.06)] overflow-hidden flex flex-col relative"
      >
        <div class="h-[2px] w-full bg-[#D5FF40]"></div>

        <div class="px-6 sm:px-9 py-4 border-b border-white/[0.08] flex items-center justify-between gap-4">
          <div class="flex items-center gap-3.5">
            <img src="/favicon.svg" alt="VocalSense" class="w-7 h-7 object-contain" />
            <div class="h-4 w-px bg-white/[0.12]"></div>
            <span class="font-mono text-[11px] uppercase tracking-[0.14em] text-[#D5FF40]">
              04 / Transaksi Selesai
            </span>
          </div>
          <span class="font-mono text-[11px] uppercase tracking-[0.12em] text-[#D5FF40]">
            Lunas &amp; Terverifikasi
          </span>
        </div>

        <div class="p-7 sm:p-10 grid grid-cols-1 md:grid-cols-[1fr_1.15fr] gap-8 sm:gap-10">
          <!-- Left Confirmation Copy -->
          <div class="flex flex-col justify-between gap-6">
            <div class="flex flex-col gap-4">
              <div class="w-12 h-12 rounded-[12px] bg-[#D5FF40] text-[#0B0C0A] flex items-center justify-center">
                <span class="material-symbols-rounded text-[28px] font-bold">check</span>
              </div>
              <div>
                <h2 class="text-[26px] font-bold tracking-tight text-white">
                  Langganan Aktif
                </h2>
                <p class="text-[13px] text-[#A1A1AA] mt-1.5 leading-relaxed">
                  Akun Anda kini menggunakan paket <strong class="text-white">{{ activeTx.plan_name }}</strong> dengan kapasitas rekam {{ activeTx.quota_seconds || 300 }} detik per take.
                </p>
              </div>
            </div>

            <div class="flex flex-col gap-2.5">
              <button
                type="button"
                @click="goToStudio"
                class="h-12 w-full rounded-[10px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#0B0C0A] text-[13.5px] font-semibold flex items-center justify-center gap-2 cursor-pointer transition-colors"
              >
                <span>Mulai Rekam di Studio</span>
                <span class="material-symbols-rounded text-[18px]">arrow_forward</span>
              </button>

              <div class="grid grid-cols-2 gap-2.5">
                <button
                  type="button"
                  @click="api.downloadInvoiceDocument(activeTx.id, `${activeTx.order_id}.html`)"
                  class="h-11 rounded-[10px] border border-white/[0.12] hover:border-[#D5FF40] text-[12.5px] font-medium text-white cursor-pointer transition-colors"
                >
                  Unduh Faktur
                </button>
                <button
                  type="button"
                  @click="goToSettings"
                  class="h-11 rounded-[10px] border border-white/[0.12] hover:border-white/30 text-[12.5px] font-medium text-[#C8C8C4] hover:text-white cursor-pointer transition-colors"
                >
                  Pengaturan Akun
                </button>
              </div>
            </div>
          </div>

          <!-- Right Hairline Receipt Ledger -->
          <div class="border-t md:border-t-0 md:border-l border-white/[0.08] pt-6 md:pt-0 md:pl-9 flex flex-col justify-center">
            <span class="font-mono text-[10.5px] uppercase tracking-[0.16em] text-[#8E8E93] mb-3">
              Bukti Transaksi &amp; e-Faktur
            </span>
            <div class="divide-y divide-white/[0.07] text-[12.5px]">
              <div class="py-3 flex justify-between gap-4">
                <span class="text-[#8E8E93]">ID Transaksi</span>
                <span class="font-mono text-white">{{ activeTx.order_id }}</span>
              </div>
              <div class="py-3 flex justify-between gap-4">
                <span class="text-[#8E8E93]">Waktu</span>
                <span class="text-white">{{ formatDateTime(activeTx.settlement_time || activeTx.created_at) }}</span>
              </div>
              <div class="py-3 flex justify-between gap-4">
                <span class="text-[#8E8E93]">Metode</span>
                <span class="text-white">{{ activeTx.payment_method }} (DOKU)</span>
              </div>
              <div class="py-3 flex justify-between gap-4">
                <span class="text-[#8E8E93]">Total Dibayar</span>
                <span class="font-semibold text-white tabular-nums">Rp {{ formatIDR(activeTx.amount) }}</span>
              </div>
              <div class="py-3 flex justify-between gap-4">
                <span class="text-[#8E8E93]">Masa Berlaku</span>
                <span class="text-white">{{ validityRangeLabel }}</span>
              </div>
              <div class="py-3 flex justify-between gap-4">
                <span class="text-[#8E8E93]">Lisensi</span>
                <span class="font-semibold text-[#D5FF40]">{{ activeTx.plan_name }} Aktif</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue';
import { useRouter } from 'vue-router';
import { api, getStoredUser, setStoredUser } from '../api/client';

const props = defineProps({
  visible: { type: Boolean, default: false },
  initialStep: { type: String, default: 'pricing' },
  initialTransaction: { type: Object, default: null },
  currentTier: { type: String, default: 'free' },
});

const emit = defineEmits(['close', 'settled', 'expired', 'updated']);
const router = useRouter();

const step = ref(props.initialStep || 'pricing');
const billingCycle = ref('monthly');
const plans = ref([]);
const selectedPlan = ref(null);
const selectedChannel = ref('DOKU Checkout');
const selectedBank = ref('BRI');
const promoInput = ref('');
const appliedPromo = ref(null);
const promoMsg = ref('');
const promoError = ref(false);
const promoBusy = ref(false);
const checkoutBusy = ref(false);
const checkingStatus = ref(false);
const errorMsg = ref('');
const statusNotice = ref('');
const activeTx = ref(null);
const copiedOrder = ref(false);

const nowTick = ref(Date.now());
let countdownTimer = null;
let pollTimer = null;
let copyResetTimer = null;

const availableBanks = ['BRI', 'BNI', 'Permata', 'Mandiri', 'BCA'];

const paymentChannels = [
  {
    id: 'DOKU Checkout',
    icon: 'payments',
    title: 'Semua Metode DOKU',
    tag: 'Direkomendasikan',
    subtitle: 'Virtual Account (BRI, BNI, Permata, CIMB, BSI, Danamon), DOKU e-Money, Alfamart, Indomaret, dan Akulaku.',
  },
  {
    id: 'Virtual Account',
    icon: 'account_balance',
    title: 'Virtual Account Bank',
    subtitle: 'Transfer langsung melalui mobile banking, internet banking, atau ATM dengan verifikasi otomatis.',
  },
  {
    id: 'E-Wallet',
    icon: 'account_balance_wallet',
    title: 'E-Wallet & Gerai Retail',
    subtitle: 'DOKU e-Money, OVO, DANA, ShopeePay, LinkAja, Alfamart, dan Indomaret.',
  },
  {
    id: 'QRIS',
    icon: 'qr_code_2',
    title: 'QRIS',
    subtitle: 'Scan kode QR lintas aplikasi pembayaran (otomatis beralih ke saluran aktif jika belum diaktifkan).',
  },
];

const displayedPricingCards = computed(() => {
  const freePlan = plans.value.find((p) => p.id === 'free') || {
    id: 'free',
    tier: 'free',
    name: 'Free Singer (Trial)',
    price: 0,
    quota_seconds: 60,
    features: [
      'Digital Chromatic Tuner dan Noise Gate',
      'Tes Rentang Vokal dan Fach (C2-C6)',
      'Batas Free Trial 3x Rekaman & Rapor',
      'Radar Chart 5 Pilar dan Deteksi Anomali',
      'Maksimal 60 Detik per Take',
    ],
  };
  const proId = billingCycle.value === 'yearly' ? 'pro_yearly' : 'pro_monthly';
  const premId = billingCycle.value === 'yearly' ? 'premium_yearly' : 'premium_monthly';
  const proPlan = plans.value.find((p) => p.id === proId) || {
    id: proId,
    tier: 'pro',
    name: 'Pro Studio',
    price: billingCycle.value === 'yearly' ? 711000 : 79000,
    monthly_equivalent: 59250,
    billing_period: 'Per bulan, batal kapan saja',
    quota_seconds: 300,
    recommended: true,
    features: [
      'Rekaman & Rapor Tanpa Batas',
      'Akses Penuh Kurikulum Gemini AI',
      'Konsultasi Maestro AI Vokal',
      'Scrubbing Audio Real-time',
      'Ekspor Rapor PDF Resmi',
      'Pembayaran Instan DOKU',
    ],
  };
  const premPlan = plans.value.find((p) => p.id === premId) || {
    id: premId,
    tier: 'premium',
    name: 'Conservatory Master',
    price: billingCycle.value === 'yearly' ? 1341000 : 149000,
    monthly_equivalent: 111750,
    billing_period: 'Per bulan, untuk institusi dan pelatih',
    quota_seconds: 900,
    features: [
      'Semua Fitur Pro Studio',
      'Sertifikasi PDF Resmi',
      'Monitoring Kelelahan Vokal',
      'Komparasi Multitrack A/B',
      'API Webhook Konservatori',
      'Dukungan Prioritas 24/7',
    ],
  };

  return [
    {
      ...freePlan,
      displayMonthlyPrice: 0,
      quotaLabel: '60 Detik per Take',
      quotaSub: 'Free Trial: Maksimal 3x Rekam & Simpan',
    },
    {
      ...proPlan,
      displayMonthlyPrice: billingCycle.value === 'yearly' ? (proPlan.monthly_equivalent || 59250) : proPlan.price,
      quotaLabel: '300 Detik (5 Menit / Take)',
      quotaSub: 'Sesi Rekam Tanpa Batas',
    },
    {
      ...premPlan,
      displayMonthlyPrice: billingCycle.value === 'yearly' ? (premPlan.monthly_equivalent || 111750) : premPlan.price,
      quotaLabel: '900 Detik (15 Menit / Take)',
      quotaSub: 'Multi-Student Roster',
    },
  ];
});

const orderPricing = computed(() => {
  if (!selectedPlan.value) return { subtotal: 0, discount: 0, tax: 0, total: 0 };
  if (appliedPromo.value) {
    return {
      subtotal: appliedPromo.value.subtotal_amount,
      discount: appliedPromo.value.discount_amount,
      tax: appliedPromo.value.tax_amount,
      total: appliedPromo.value.grand_total,
    };
  }
  const sub = Number(selectedPlan.value.price || 0);
  const tax = Math.round(sub * 0.11);
  return { subtotal: sub, discount: 0, tax, total: sub + tax };
});

const selectedChannelLabel = computed(() => {
  if (selectedChannel.value === 'Virtual Account') return `${selectedBank.value} VA`;
  if (selectedChannel.value === 'DOKU Checkout') return 'Semua Metode';
  return selectedChannel.value;
});

const formattedCountdown = computed(() => {
  if (!activeTx.value?.expires_at) return '60:00';
  const diffMs = Math.max(0, new Date(activeTx.value.expires_at).getTime() - nowTick.value);
  const totalSec = Math.floor(diffMs / 1000);
  const mm = String(Math.floor(totalSec / 60)).padStart(2, '0');
  const ss = String(totalSec % 60).padStart(2, '0');
  return `${mm}:${ss}`;
});

const countdownProgressPct = computed(() => {
  if (!activeTx.value?.expires_at) return 100;
  const expMs = new Date(activeTx.value.expires_at).getTime();
  const createdMs = activeTx.value.created_at ? new Date(activeTx.value.created_at).getTime() : expMs - 3600000;
  const total = Math.max(60000, expMs - createdMs);
  const remaining = Math.max(0, expMs - nowTick.value);
  return Math.min(100, Math.max(0, Math.round((remaining / total) * 100)));
});

const paymentFlowLines = computed(() => {
  const amtStr = `Rp ${formatIDR(activeTx.value?.amount || 0)}`;
  return [
    {
      title: 'Buka halaman DOKU Checkout',
      desc: 'Pilih Virtual Account, e-Wallet, atau gerai retail resmi pada tab pembayaran DOKU.',
    },
    {
      title: `Transfer tepat ${amtStr}`,
      desc: 'Kode bayar dan nominal terverifikasi otomatis begitu transaksi Anda diselesaikan.',
    },
    {
      title: 'Kuota studio aktif seketika',
      desc: 'Notifikasi webhook DOKU langsung mengaktifkan paket baru di akun VocalSense Anda.',
    },
  ];
});

const validityRangeLabel = computed(() => {
  if (!activeTx.value) return '-';
  const start = new Date(activeTx.value.settlement_time || activeTx.value.created_at || Date.now());
  const end = activeTx.value.tier_expires_at
    ? new Date(activeTx.value.tier_expires_at)
    : new Date(start.getTime() + (activeTx.value.billing_cycle === 'yearly' ? 365 : 30) * 86400000);
  return `${start.toLocaleDateString('id-ID', { day: '2-digit', month: 'short', year: 'numeric' })} - ${end.toLocaleDateString('id-ID', { day: '2-digit', month: 'short', year: 'numeric' })}`;
});

function formatIDR(val) {
  return Math.round(Number(val) || 0).toLocaleString('id-ID');
}

function formatDateTime(iso) {
  if (!iso) return '-';
  return new Date(iso).toLocaleString('id-ID', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }) + ' WIB';
}

function isCurrentTier(tier) {
  return (props.currentTier || 'free').toLowerCase() === String(tier || '').toLowerCase();
}

async function copyOrderId() {
  if (!activeTx.value?.order_id) return;
  try {
    await navigator.clipboard.writeText(activeTx.value.order_id);
    copiedOrder.value = true;
    if (copyResetTimer) clearTimeout(copyResetTimer);
    copyResetTimer = setTimeout(() => {
      copiedOrder.value = false;
    }, 1800);
  } catch {}
}

async function ensurePlansLoaded() {
  if (plans.value.length > 0) return;
  try {
    const res = await api.getSubscriptionPlans();
    plans.value = Array.isArray(res?.plans) ? res.plans : [];
  } catch {}
}

function selectPlan(card) {
  if (card.price === 0 || isCurrentTier(card.tier)) return;
  selectedPlan.value = card;
  appliedPromo.value = null;
  promoInput.value = '';
  promoMsg.value = '';
  errorMsg.value = '';
  step.value = 'method';
}

async function applyPromoCode() {
  if (!selectedPlan.value || !promoInput.value.trim()) return;
  promoBusy.value = true;
  promoMsg.value = '';
  promoError.value = false;
  try {
    const res = await api.validatePromoCode(selectedPlan.value.id, promoInput.value.trim());
    appliedPromo.value = res;
    promoMsg.value = `Promo ${res.promo_code} aktif (hemat ${res.discount_pct}%).`;
  } catch (err) {
    appliedPromo.value = null;
    promoError.value = true;
    promoMsg.value = err.message || 'Kode promo tidak valid.';
  } finally {
    promoBusy.value = false;
  }
}

async function proceedCheckout() {
  if (!selectedPlan.value) return;
  checkoutBusy.value = true;
  errorMsg.value = '';
  statusNotice.value = '';
  try {
    const tx = await api.checkoutSubscription({
      plan_id: selectedPlan.value.id,
      payment_method: selectedChannel.value,
      bank_code: selectedBank.value.toLowerCase(),
      promo_code: appliedPromo.value?.promo_code || undefined,
    });
    activeTx.value = tx;
    step.value = 'qris';
    emit('updated');
    if (tx?.payment_url) {
      window.open(tx.payment_url, '_blank', 'noopener,noreferrer');
    }
  } catch (err) {
    errorMsg.value = err.message || 'Gagal membuat transaksi DOKU.';
  } finally {
    checkoutBusy.value = false;
  }
}

function syncUserTierLocal(newTier) {
  if (!newTier) return;
  const stored = getStoredUser();
  if (stored) {
    setStoredUser({ ...stored, tier: newTier });
    window.dispatchEvent(new Event('auth-change'));
    window.dispatchEvent(new Event('storage'));
  }
}

async function checkTransactionNow(manual = false) {
  if (!activeTx.value?.order_id) return;
  if (manual) checkingStatus.value = true;
  statusNotice.value = '';
  try {
    const tx = await api.getTransactionStatus(activeTx.value.order_id);
    activeTx.value = tx;
    if (tx.status === 'settled') {
      stopTimers();
      syncUserTierLocal(tx.user_tier);
      step.value = 'success';
      emit('settled', tx);
    } else if (tx.status === 'expired' || tx.status === 'failed') {
      stopTimers();
      emit('expired', tx);
      closeModal();
    } else if (manual) {
      statusNotice.value = 'Pembayaran masih menunggu konfirmasi dari DOKU. Selesaikan transfer pada halaman DOKU lalu coba cek kembali.';
    }
  } catch (err) {
    if (manual) statusNotice.value = err.message || 'Gagal memeriksa status transaksi.';
  } finally {
    if (manual) checkingStatus.value = false;
  }
}

async function cancelActivePayment() {
  stopTimers();
  if (activeTx.value?.order_id) {
    try {
      await api.cancelTransaction(activeTx.value.order_id);
      emit('updated');
    } catch {}
  }
  closeModal();
}

function stopTimers() {
  if (countdownTimer) {
    clearInterval(countdownTimer);
    countdownTimer = null;
  }
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

function startTimers() {
  stopTimers();
  nowTick.value = Date.now();
  countdownTimer = setInterval(() => {
    nowTick.value = Date.now();
    if (activeTx.value?.expires_at && new Date(activeTx.value.expires_at).getTime() <= nowTick.value) {
      checkTransactionNow(false);
    }
  }, 1000);
  pollTimer = setInterval(() => {
    checkTransactionNow(false);
  }, 5000);
}

function closeModal() {
  stopTimers();
  emit('close');
}

function handleBackdropClick() {
  if (step.value !== 'qris') closeModal();
}

function onKeydown(e) {
  if (e.key === 'Escape' && props.visible && step.value !== 'qris') {
    closeModal();
  }
}

function goToStudio() {
  closeModal();
  router.push('/studio');
}

function goToSettings() {
  closeModal();
  router.push('/settings#tagihan');
}

watch(
  () => [props.visible, props.initialStep, props.initialTransaction],
  ([vis, initStep, initTx]) => {
    if (!vis) {
      stopTimers();
      return;
    }
    ensurePlansLoaded();
    errorMsg.value = '';
    statusNotice.value = '';
    copiedOrder.value = false;
    step.value = initStep || 'pricing';
    if (initTx) {
      activeTx.value = initTx;
    }
    if (step.value === 'qris' && activeTx.value) {
      startTimers();
    } else {
      stopTimers();
    }
  },
  { immediate: true },
);

watch(step, (val) => {
  if (props.visible && val === 'qris' && activeTx.value) {
    startTimers();
  } else {
    stopTimers();
  }
});

onMounted(() => {
  window.addEventListener('keydown', onKeydown);
});

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown);
  if (copyResetTimer) clearTimeout(copyResetTimer);
  stopTimers();
});
</script>
