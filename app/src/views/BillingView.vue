<template>
  <div class="billing-view min-h-screen lg:h-screen lg:min-h-[860px] bg-[#0F0F0F] text-white font-['Poppins'] px-4 sm:px-8 py-6 flex flex-col justify-between gap-6 selection:bg-[#D5FF40] selection:text-[#0F0F0F]">
    <!-- Top Nav_Bar (48px, #191917, border #282824) -->
    <header class="h-12 shrink-0 rounded-[10px] bg-[#191917] border border-[#282824] px-2.5 sm:px-4 flex items-center justify-between gap-2 sm:gap-4">
      <div class="flex items-center gap-2 sm:gap-3 min-w-0">
        <button
          type="button"
          @click="isNavOpen = true"
          class="w-8 h-8 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 flex items-center justify-center text-[#C0C2B8] hover:text-white transition-colors shrink-0 cursor-pointer"
          title="Menu Navigasi dan Pengaturan"
        >
          <span class="material-symbols-rounded text-[18px]">menu</span>
        </button>

        <div class="flex items-center gap-2 min-w-0">
          <span
            class="w-2 h-2 rounded-full shrink-0"
            :class="viewMode === 'error' ? 'bg-[#EF4444]' : 'bg-[#D5FF40]'"
          ></span>
          <router-link to="/" class="text-[13px] font-semibold text-white hover:text-[#D5FF40] transition-colors whitespace-nowrap shrink-0">
            VocalSense AI
          </router-link>
          <span class="hidden md:inline text-[#52525B] text-xs shrink-0">/</span>
          <span class="hidden md:inline text-xs text-[#C0C2B8] truncate">Profil dan Tagihan Langganan</span>
        </div>
      </div>

      <div class="flex items-center gap-2 sm:gap-3 shrink-0">
        <!-- Status / Tier Tag -->
        <span
          v-if="viewMode === 'error'"
          class="hidden lg:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[4px] bg-[#2A0E0E] border border-[#EF4444] text-[#FCA5A5] text-[10.5px] font-semibold whitespace-nowrap"
        >
          <span class="w-1.5 h-1.5 rounded-full bg-[#EF4444]"></span>
          Status Transaksi: Gagal
        </span>
        <span
          v-else
          class="hidden lg:inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[4px] bg-[#1F2605] border border-[#3A4D0F] text-[#D5FF40] text-[10.5px] font-semibold whitespace-nowrap"
        >
          <span class="w-1.5 h-1.5 rounded-full bg-[#D5FF40]"></span>
          Paket Aktif: {{ tierLabel }}
        </span>

        <!-- Primary Action CTA -->
        <button
          type="button"
          @click="openPricingModal"
          class="h-[34px] px-3 sm:px-4 rounded-[8px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#191917] text-[11px] font-semibold flex items-center whitespace-nowrap shrink-0 transition-colors cursor-pointer"
        >
          <span class="sm:hidden">{{ viewMode === 'error' ? 'Bayar Ulang' : 'Upgrade Pro' }}</span>
          <span class="hidden sm:inline">{{ viewMode === 'error' ? 'Coba Bayar Ulang' : 'Tingkatkan ke Pro Studio' }}</span>
        </button>

        <!-- Avatar Link -->
        <router-link
          to="/profile"
          class="w-8 h-8 rounded-full bg-[#282824] border border-[#3F3F3E] hover:border-[#D5FF40] flex items-center justify-center text-[11px] font-bold text-white transition-colors overflow-hidden shadow-sm"
          :title="`Profil: ${userName}`"
        >
          <UserAvatar :src="userAvatar" :alt="userName || 'Vokalis'" :initials="initials" img-class="w-full h-full object-cover rounded-full" />
        </router-link>
      </div>
    </header>

    <!-- Main Center Area -->
    <main class="flex-1 min-h-0 flex items-center justify-center">
      <!-- Loading -->
      <div v-if="isLoading" class="flex flex-col items-center gap-3 text-[#C0C2B8]">
        <div class="w-8 h-8 rounded-full border-2 border-[#D5FF40] border-t-transparent animate-spin"></div>
        <span class="text-xs">Memuat riwayat transaksi DOKU...</span>
      </div>

      <!-- Screen 02: Screen_Billing_10_Empty_State -->
      <section
        v-else-if="viewMode === 'empty'"
        class="w-full max-w-[640px] rounded-[16px] bg-[#191917] border border-[#282824] p-8 sm:p-9 flex flex-col gap-[18px] shadow-[0_24px_48px_rgba(0,0,0,0.75)]"
      >
        <div class="flex items-center gap-3.5">
          <div class="w-11 h-11 rounded-[10px] bg-[#1F2605] border border-[#3A4D0F] text-[#D5FF40] flex items-center justify-center shrink-0">
            <span class="material-symbols-rounded text-[22px]">receipt_long</span>
          </div>
          <div>
            <h1 class="text-[16px] font-bold text-white">Belum Ada Riwayat Transaksi</h1>
            <p class="text-[11.5px] text-[#8E8E93]">Akun aktif pada paket Free Singer dengan batas rekam 60 detik</p>
          </div>
        </div>

        <div class="h-[1px] w-full bg-[#282824]"></div>

        <p class="text-[11.5px] leading-[18px] text-[#C0C2B8]">
          Tingkatkan ke VocalSense Pro untuk membuka durasi rekam 300 detik, analisis AI Coach, dan ekspor rapor PDF lengkap. Seluruh riwayat transaksi otomatis tersimpan di sini.
        </p>

        <ul class="flex flex-col gap-2 text-[11.5px] text-[#C0C2B8]">
          <li class="flex items-start gap-2.5"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span>Pembayaran DOKU: QRIS, Virtual Account bank, E-Wallet, dan Kartu Kredit</span></li>
          <li class="flex items-start gap-2.5"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span>Bukti Pembayaran &amp; Invoice: Tersimpan otomatis dan siap diunduh</span></li>
          <li class="flex items-start gap-2.5"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#D5FF40] shrink-0"></span><span>Lisensi Cloud Instan: Paket langsung aktif otomatis setelah pembayaran terkonfirmasi</span></li>
        </ul>

        <div>
          <button
            type="button"
            @click="openPricingModal"
            class="h-11 px-5 rounded-[10px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#191917] text-xs font-semibold inline-flex items-center transition-colors cursor-pointer"
          >
            Lihat Paket Langganan Pro
          </button>
        </div>
      </section>

      <!-- Screen 03: Screen_Billing_11_Error_State -->
      <section
        v-else-if="viewMode === 'error'"
        class="w-full max-w-[640px] rounded-[16px] bg-[#191917] border border-[#282824] p-8 sm:p-9 flex flex-col gap-[18px] shadow-[0_24px_48px_rgba(0,0,0,0.75)]"
      >
        <div class="flex items-center gap-3.5">
          <div class="w-11 h-11 rounded-[10px] bg-[#2A0E0E] border border-[#EF4444]/60 text-[#EF4444] flex items-center justify-center shrink-0">
            <span class="material-symbols-rounded text-[22px]">error</span>
          </div>
          <div>
            <h1 class="text-[16px] font-bold text-white">
              {{ latestFailedTx?.status === 'expired' ? 'Transaksi Kedaluwarsa' : 'Transaksi Gagal Diproses' }}
            </h1>
            <p class="text-[11.5px] text-[#8E8E93]">
              {{ latestFailedTx?.status === 'expired'
                ? 'Batas waktu pembayaran berakhir sebelum konfirmasi diterima'
                : 'Pembayaran dibatalkan atau ditolak oleh penerbit / payment gateway' }}
            </p>
          </div>
        </div>

        <div class="h-[1px] w-full bg-[#282824]"></div>

        <p class="text-[11.5px] leading-[18px] text-[#C0C2B8]">
          {{ latestFailedTx?.status === 'expired'
            ? `Sistem payment gateway DOKU tidak mendeteksi transfer dana sebelum batas waktu berakhir (${latestFailedTx?.order_id || 'tanpa ID'}). Saldo rekening Anda tidak terpotong pada sesi ini.`
            : `Transaksi ${latestFailedTx?.order_id || ''} melalui ${latestFailedTx?.payment_method || 'DOKU Checkout'} berstatus gagal atau dibatalkan. Saldo rekening Anda tidak terpotong pada sesi ini.` }}
        </p>

        <ul class="flex flex-col gap-2 text-[11.5px] text-[#C0C2B8]">
          <li class="flex items-start gap-2.5"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#EF4444] shrink-0"></span><span>Saldo Terlindungi: Dana Anda aman dan tidak terdebit oleh sistem pembayaran</span></li>
          <li class="flex items-start gap-2.5"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#EF4444] shrink-0"></span><span>Kode Transaksi Baru: Anda dapat membuat kode QRIS atau VA baru tanpa denda</span></li>
          <li class="flex items-start gap-2.5"><span class="mt-1.5 w-1.5 h-1.5 rounded-full bg-[#EF4444] shrink-0"></span><span>Bantuan Siaga: Tim finance VocalSense siap membantu konfirmasi manual</span></li>
        </ul>

        <div class="flex flex-wrap items-center gap-3">
          <button
            type="button"
            @click="openPricingModal"
            class="h-11 px-5 rounded-[10px] bg-[#D5FF40] hover:bg-[#c8f230] text-[#191917] text-xs font-semibold inline-flex items-center transition-colors cursor-pointer"
          >
            Coba Pembayaran Ulang
          </button>
          <button
            v-if="hasSettledHistory"
            type="button"
            @click="showFullLedger = true"
            class="h-11 px-4 rounded-[10px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 text-xs font-medium text-white cursor-pointer"
          >
            Lihat Riwayat Faktur ({{ invoices.length }})
          </button>
        </div>
      </section>

      <!-- Populated Ledger (when user has settled or active pending transactions) -->
      <section
        v-else
        class="w-full max-w-[1040px] rounded-[16px] bg-[#191917] border border-[#282824] p-6 sm:p-7 flex flex-col gap-5 shadow-[0_24px_48px_rgba(0,0,0,0.75)]"
      >
        <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#282824] pb-4">
          <div>
            <h1 class="text-[16px] font-bold text-white">Riwayat Tagihan dan Invoice</h1>
            <p class="text-[11.5px] text-[#8E8E93]">Seluruh transaksi DOKU Anda tersimpan dan dapat diunduh kapan saja.</p>
          </div>
          <div class="flex items-center gap-2.5">
            <button
              type="button"
              @click="api.downloadInvoicesZip()"
              class="h-9 px-3.5 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 text-[11px] font-medium text-white cursor-pointer"
            >
              Unduh Semua ZIP
            </button>
            <button
              type="button"
              @click="openPricingModal"
              class="h-9 px-3.5 rounded-[8px] bg-[#D5FF40] text-[#191917] text-[11px] font-semibold cursor-pointer"
            >
              Ubah / Perpanjang Paket
            </button>
          </div>
        </div>

        <div class="flex flex-col gap-2.5 max-h-[460px] overflow-y-auto">
          <div
            v-for="tx in invoices"
            :key="tx.id"
            class="rounded-[10px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/50 px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-colors"
          >
            <div class="flex flex-col gap-0.5">
              <div class="flex items-center gap-2.5">
                <span class="text-xs font-semibold text-white tabular-nums">{{ tx.order_id }}</span>
                <span
                  class="px-2 py-0.5 rounded-[5px] text-[10px] font-semibold"
                  :class="tx.status === 'settled'
                    ? 'bg-[#1F2605] text-[#D5FF40]'
                    : (tx.status === 'pending' ? 'bg-[#241A08] text-[#FBBF24]' : 'bg-[#2A0E0E] text-[#FCA5A5]')"
                >
                  {{ tx.status === 'settled' ? 'Berhasil' : (tx.status === 'pending' ? 'Menunggu' : 'Gagal') }}
                </span>
              </div>
              <div class="text-[11px] text-[#8E8E93] flex flex-wrap items-center gap-x-2.5 gap-y-0.5">
                <span>{{ tx.plan_name }}</span>
                <span class="text-[#52525B]">/</span>
                <span>{{ tx.payment_method }}</span>
                <span class="text-[#52525B]">/</span>
                <span>{{ formatDate(tx.created_at) }}</span>
              </div>
            </div>

            <div class="flex items-center gap-3 shrink-0">
              <span class="text-xs font-bold text-white">Rp {{ formatIDR(tx.amount) }}</span>
              <button
                v-if="tx.status === 'pending'"
                type="button"
                @click="resumePendingTx(tx)"
                class="h-8 px-3 rounded-[7px] bg-[#D5FF40] text-[#191917] text-[11px] font-semibold cursor-pointer"
              >
                Lanjutkan Bayar
              </button>
              <button
                v-else-if="tx.status === 'settled'"
                type="button"
                @click="openReceipt(tx)"
                class="h-8 px-3 rounded-[7px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40]/60 text-[11px] font-medium text-white cursor-pointer"
              >
                Lihat Bukti
              </button>
              <button
                type="button"
                @click="api.downloadInvoiceDocument(tx.id, `${tx.order_id}.html`)"
                class="h-8 px-3 rounded-[7px] bg-[#191917] border border-[#282824] hover:border-[#D5FF40]/60 text-[11px] font-medium text-[#D5FF40] cursor-pointer"
              >
                Unduh e-Faktur
              </button>
            </div>
          </div>
        </div>
      </section>
    </main>

    <!-- Bottom_Status_Bar -->
    <footer class="h-8 shrink-0 px-1 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-[10px] text-[#71717A]">
      <div class="flex items-center gap-2">
        <span
          class="w-1.5 h-1.5 rounded-full"
          :class="viewMode === 'error' ? 'bg-[#EF4444]' : 'bg-[#D5FF40]'"
        ></span>
        <span>
          {{ viewMode === 'error' ? 'Status Gateway: Menunggu Permintaan Pembayaran Baru' : 'Pembayaran Aman Terverifikasi DOKU' }}
        </span>
      </div>
      <div class="flex items-center gap-3 flex-wrap">
        <span>
          {{ viewMode === 'error' ? failedTxDiagnostic : 'SSL 256-bit, PCI-DSS, HMAC-SHA256' }}
        </span>
        <span class="text-[#3F3F3E]">|</span>
        <router-link to="/terms" class="hover:text-[#D5FF40] transition-colors">Syarat &amp; Ketentuan</router-link>
        <router-link to="/privacy" class="hover:text-[#D5FF40] transition-colors">Privasi</router-link>
        <router-link to="/refund" class="hover:text-[#D5FF40] transition-colors">Refund</router-link>
      </div>
    </footer>

    <!-- Screens 04-07 Modals -->
    <BillingSuiteModals
      :visible="modalOpen"
      :initial-step="modalStep"
      :initial-transaction="modalTx"
      :current-tier="userTier"
      @close="modalOpen = false"
      @settled="handlePaymentSettled"
      @expired="handlePaymentExpired"
      @updated="loadBillingState"
    />

    <StudioBurgerDrawer
      :open="isNavOpen"
      page-title="Profil dan Tagihan Langganan"
      page-subtitle="Manajemen paket langganan dan riwayat invoice DOKU."
      @close="isNavOpen = false"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue';
import { useRoute } from 'vue-router';
import { api, getStoredUser } from '../api/client';
import BillingSuiteModals from '../components/BillingSuiteModals.vue';
import StudioBurgerDrawer from '../components/StudioBurgerDrawer.vue';
import UserAvatar from '../components/UserAvatar.vue';

const route = useRoute();

const isNavOpen = ref(false);
const isLoading = ref(true);
const invoices = ref([]);
const userTier = ref('free');
const userName = ref('Vokalis');
const userAvatar = ref(getStoredUser()?.avatar_url || null);
const showFullLedger = ref(false);

const modalOpen = ref(false);
const modalStep = ref('pricing');
const modalTx = ref(null);

const initials = computed(() => {
  const parts = (userName.value || 'VS').trim().split(/\s+/);
  return parts.slice(0, 2).map((p) => p[0]?.toUpperCase() || '').join('') || 'VS';
});

const tierLabel = computed(() => {
  const t = (userTier.value || 'free').toLowerCase();
  if (t === 'premium') return 'Conservatory Master';
  if (t === 'pro') return 'Pro Studio';
  return 'Free Singer';
});

const hasSettledHistory = computed(() => invoices.value.some((i) => i.status === 'settled'));
const latestFailedTx = computed(() => {
  const top = invoices.value[0];
  if (top && (top.status === 'expired' || top.status === 'failed')) return top;
  return null;
});

const failedTxDiagnostic = computed(() => {
  const tx = latestFailedTx.value;
  if (!tx) return 'Status Gateway: Siap menerima transaksi baru';
  const statusLabel = tx.status === 'expired' ? 'Kedaluwarsa' : 'Gagal / Dibatalkan';
  const ref = tx.order_id ? `Ref: ${tx.order_id}` : 'Ref tidak tersedia';
  const method = tx.payment_method ? `Metode: ${tx.payment_method}` : 'DOKU Checkout';
  return `${ref}, ${method}, Status: ${statusLabel}`;
});

const viewMode = computed(() => {
  if (invoices.value.length === 0) return 'empty';
  if (!showFullLedger.value && latestFailedTx.value) return 'error';
  return 'populated';
});

function formatIDR(val) {
  return Math.round(Number(val) || 0).toLocaleString('id-ID');
}

function formatDate(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleDateString('id-ID', { day: '2-digit', month: 'short', year: 'numeric' });
}

function openPricingModal() {
  modalTx.value = null;
  modalStep.value = 'pricing';
  modalOpen.value = true;
}

function resumePendingTx(tx) {
  modalTx.value = tx;
  modalStep.value = 'qris';
  modalOpen.value = true;
}

function openReceipt(tx) {
  modalTx.value = tx;
  modalStep.value = 'success';
  modalOpen.value = true;
}

function syncAuth() {
  const stored = getStoredUser();
  if (stored) {
    userTier.value = stored.tier || 'free';
    userName.value = stored.name || 'Vokalis';
    userAvatar.value = stored.avatar_url || null;
  }
}

async function loadBillingState() {
  try {
    syncAuth();
    const [meRes, invRes] = await Promise.all([
      api.getMe().catch(() => null),
      api.getInvoices().catch(() => []),
    ]);
    if (meRes?.user) {
      userTier.value = meRes.user.tier || 'free';
      userName.value = meRes.user.name || 'Vokalis';
      userAvatar.value = meRes.user.avatar_url || userAvatar.value;
    }
    invoices.value = Array.isArray(invRes) ? invRes : [];
  } finally {
    isLoading.value = false;
  }
}

async function handlePaymentSettled(tx) {
  showFullLedger.value = true;
  if (tx?.user_tier) userTier.value = tx.user_tier;
  await loadBillingState();
}

async function handlePaymentExpired() {
  showFullLedger.value = false;
  await loadBillingState();
}

onMounted(async () => {
  window.addEventListener('auth-change', syncAuth);
  window.addEventListener('storage', syncAuth);
  await loadBillingState();
  const callbackOrderId = route.query.order_id;
  if (typeof callbackOrderId === 'string' && callbackOrderId.trim()) {
    try {
      const tx = await api.getTransactionStatus(callbackOrderId.trim());
      await loadBillingState();
      if (tx?.status === 'settled') {
        openReceipt(tx);
      } else if (tx?.status === 'pending') {
        resumePendingTx(tx);
      }
    } catch {}
  } else if (route.query.upgrade === '1') {
    openPricingModal();
  }
});
</script>
