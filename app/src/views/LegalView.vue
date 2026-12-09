<template>
  <div class="min-h-screen bg-[#0F0F0F] text-white font-['Poppins'] px-4 sm:px-8 py-6 flex flex-col gap-6 selection:bg-[#D5FF40] selection:text-[#0F0F0F]">
    <header class="h-12 max-w-[920px] w-full mx-auto rounded-[10px] bg-[#191917] border border-[#282824] px-4 flex items-center justify-between gap-4">
      <div class="flex items-center gap-2 min-w-0">
        <span class="w-2 h-2 rounded-full bg-[#D5FF40] shrink-0"></span>
        <router-link to="/" class="text-[13px] font-semibold text-white hover:text-[#D5FF40] transition-colors shrink-0">
          VocalSense AI
        </router-link>
        <span class="text-[#52525B] text-xs">/</span>
        <span class="text-xs text-[#C0C2B8] truncate">Dokumen Legal &amp; Kepatuhan</span>
      </div>

      <router-link
        to="/billing"
        class="h-8 px-3 rounded-[8px] bg-[#131313] border border-[#282824] hover:border-[#D5FF40]/60 text-[11px] font-medium text-white flex items-center transition-colors"
      >
        Kembali ke Billing
      </router-link>
    </header>

    <main class="max-w-[920px] w-full mx-auto flex flex-col gap-5">
      <!-- Tabs -->
      <nav class="flex flex-wrap gap-2">
        <router-link
          to="/terms"
          class="h-9 px-4 rounded-[8px] text-xs font-semibold flex items-center border transition-colors"
          :class="activeTab === 'terms' ? 'bg-[#1F2605] border-[#D5FF40] text-[#D5FF40]' : 'bg-[#191917] border-[#282824] text-[#A1A1AA] hover:text-white'"
        >
          Syarat &amp; Ketentuan
        </router-link>
        <router-link
          to="/privacy"
          class="h-9 px-4 rounded-[8px] text-xs font-semibold flex items-center border transition-colors"
          :class="activeTab === 'privacy' ? 'bg-[#1F2605] border-[#D5FF40] text-[#D5FF40]' : 'bg-[#191917] border-[#282824] text-[#A1A1AA] hover:text-white'"
        >
          Kebijakan Privasi (UU PDP)
        </router-link>
        <router-link
          to="/refund"
          class="h-9 px-4 rounded-[8px] text-xs font-semibold flex items-center border transition-colors"
          :class="activeTab === 'refund' ? 'bg-[#1F2605] border-[#D5FF40] text-[#D5FF40]' : 'bg-[#191917] border-[#282824] text-[#A1A1AA] hover:text-white'"
        >
          Kebijakan Pengembalian Dana
        </router-link>
      </nav>

      <!-- Terms of Service -->
      <article
        v-if="activeTab === 'terms'"
        class="rounded-[16px] bg-[#191917] border border-[#282824] p-6 sm:p-8 flex flex-col gap-5 text-xs leading-relaxed text-[#C0C2B8]"
      >
        <div class="border-b border-[#282824] pb-4">
          <h1 class="text-lg font-bold text-white">Syarat dan Ketentuan Layanan (Terms of Service)</h1>
          <p class="text-[11px] text-[#8E8E93] mt-1">Pembaruan terakhir: 1 Desember 2026, VocalSense AI Indonesia</p>
        </div>

        <section class="flex flex-col gap-1.5">
          <h2 class="text-sm font-semibold text-white">1. Ruang Lingkup Layanan</h2>
          <p>
            VocalSense AI menyediakan platform analisis vokal berbasis pemrosesan sinyal digital (DSP) dan kecerdasan buatan (AI Vocal Coach) untuk membantu evaluasi intonasi, rentang vokal, resonansi, dan latihan bernyanyi. Rekomendasi AI bersifat edukatif dan bukan merupakan saran medis maupun diagnosis klinis THT/foniatri.
          </p>
        </section>

        <section class="flex flex-col gap-1.5">
          <h2 class="text-sm font-semibold text-white">2. Akun, Kuota, dan Langganan</h2>
          <p>
            Pengguna wajib memberikan informasi pendaftaran yang benar dan menjaga kerahasiaan kata sandi serta kode 2FA. Paket berbayar (Pro Studio dan Conservatory Master) berlaku sesuai durasi periode yang dipilih (30 hari atau 365 hari) dan diproses melalui payment gateway resmi <strong>DOKU</strong>.
          </p>
        </section>

        <section class="flex flex-col gap-1.5">
          <h2 class="text-sm font-semibold text-white">3. Penggunaan yang Dilarang</h2>
          <p>
            Pengguna dilarang mengunggah berkas non-audio atau berbahaya, melakukan otomasi/scraping berlebihan, membuat akun ganda untuk menyalahgunakan batas Free Trial, atau mencoba mengakses rekaman milik pengguna lain. Pelanggaran dapat mengakibatkan penangguhan akun.
          </p>
        </section>

        <section class="flex flex-col gap-1.5">
          <h2 class="text-sm font-semibold text-white">4. Hak Kekayaan Intelektual</h2>
          <p>
            Seluruh rekaman suara yang diunggah tetap menjadi hak milik pengguna. Dengan mengunggah audio, pengguna memberikan lisensi terbatas kepada VocalSense AI semata-mata untuk memproses analisis akustik dan menampilkan rapor pada akun pengguna.
          </p>
        </section>
      </article>

      <!-- Privacy Policy -->
      <article
        v-else-if="activeTab === 'privacy'"
        class="rounded-[16px] bg-[#191917] border border-[#282824] p-6 sm:p-8 flex flex-col gap-5 text-xs leading-relaxed text-[#C0C2B8]"
      >
        <div class="border-b border-[#282824] pb-4">
          <h1 class="text-lg font-bold text-white">Kebijakan Privasi &amp; Perlindungan Data Pribadi</h1>
          <p class="text-[11px] text-[#8E8E93] mt-1">Sesuai UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (UU PDP)</p>
        </div>

        <section class="flex flex-col gap-1.5">
          <h2 class="text-sm font-semibold text-white">1. Data yang Kami Kumpulkan</h2>
          <p>
            Kami mengumpulkan data akun (nama, email, hash kata sandi), data transaksi langganan (nomor invoice dan status pembayaran dari DOKU; kami tidak pernah menyimpan nomor kartu kredit atau PIN e-wallet Anda), serta berkas rekaman audio dan metrik akustik vokal yang Anda kirimkan secara sadar melalui Studio.
          </p>
        </section>

        <section class="flex flex-col gap-1.5">
          <h2 class="text-sm font-semibold text-white">2. Keamanan Data Suara</h2>
          <p>
            Setiap rekaman suara disimpan secara privat dan dilindungi oleh autentikasi serta verifikasi kepemilikan akun. Rekaman audio tidak dibagikan kepada pihak ketiga untuk pelatihan model AI publik tanpa persetujuan eksplisit pengguna.
          </p>
        </section>

        <section class="flex flex-col gap-1.5">
          <h2 class="text-sm font-semibold text-white">3. Hak Pengguna atas Data</h2>
          <p>
            Anda berhak mengakses, memperbaiki, mengunduh, dan menghapus riwayat rekaman vokal beserta berkas audionya kapan saja melalui halaman Analitik atau Pengaturan Akun. Untuk permintaan penghapusan akun penuh, hubungi tim dukungan kami.
          </p>
        </section>
      </article>

      <!-- Refund Policy -->
      <article
        v-else
        class="rounded-[16px] bg-[#191917] border border-[#282824] p-6 sm:p-8 flex flex-col gap-5 text-xs leading-relaxed text-[#C0C2B8]"
      >
        <div class="border-b border-[#282824] pb-4">
          <h1 class="text-lg font-bold text-white">Kebijakan Pembatalan &amp; Pengembalian Dana (Refund Policy)</h1>
          <p class="text-[11px] text-[#8E8E93] mt-1">Berlaku untuk seluruh transaksi melalui DOKU Checkout</p>
        </div>

        <section class="flex flex-col gap-1.5">
          <h2 class="text-sm font-semibold text-white">1. Pembatalan Langganan</h2>
          <p>
            Pembayaran melalui DOKU Checkout bersifat prabayar per periode (tidak melakukan auto-debit sepihak tanpa persetujuan). Jika Anda membatalkan langganan melalui halaman Pengaturan, akses paket Pro/Master tetap aktif hingga akhir masa berlaku yang telah dibayar.
          </p>
        </section>

        <section class="flex flex-col gap-1.5">
          <h2 class="text-sm font-semibold text-white">2. Ketentuan Pengembalian Dana</h2>
          <p>
            Pengembalian dana (refund) dapat diajukan dalam waktu <strong>7 hari kalender</strong> sejak transaksi berhasil apabila terjadi: (a) pembayaran ganda (double charge) untuk invoice yang sama, atau (b) gangguan teknis sistem VocalSense yang membuat fitur berbayar tidak dapat digunakan sama sekali dan tidak dapat diselesaikan dalam 3×24 jam.
          </p>
        </section>

        <section class="flex flex-col gap-1.5">
          <h2 class="text-sm font-semibold text-white">3. Prosedur Pengajuan</h2>
          <p>
            Kirimkan nomor referensi transaksi (<span class="font-medium text-[#D5FF40]">VS-TRX-...</span>), email akun, dan bukti transfer ke tim dukungan VocalSense. Proses verifikasi dan pengembalian dana memerlukan waktu 5–10 hari kerja sesuai kebijakan bank/channel DOKU terkait.
          </p>
        </section>
      </article>
    </main>
  </div>
</template>

<script setup>
import { computed } from 'vue';
import { useRoute } from 'vue-router';

const route = useRoute();

const activeTab = computed(() => {
  if (route.path === '/privacy') return 'privacy';
  if (route.path === '/refund') return 'refund';
  return 'terms';
});
</script>
