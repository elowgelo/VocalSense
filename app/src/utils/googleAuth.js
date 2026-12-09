/**
 * Official Google Identity Services (GIS) OAuth 2.0 Integration
 * VocalSense AI Suite
 */
import { api } from '../api/client';

const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || '121312278117-63qnnk2a1ktdtiqf9g1uth6k0cpo8sc7.apps.googleusercontent.com';

function waitForGoogleScript(timeoutMs = 6000) {
  return new Promise((resolve, reject) => {
    if (window.google?.accounts?.oauth2) {
      return resolve(window.google);
    }
    const startTime = Date.now();
    const interval = setInterval(() => {
      if (window.google?.accounts?.oauth2) {
        clearInterval(interval);
        resolve(window.google);
      } else if (Date.now() - startTime > timeoutMs) {
        clearInterval(interval);
        reject(new Error('Gagal memuat Google Identity Services SDK. Pastikan Anda terhubung ke internet.'));
      }
    }, 100);
  });
}

export async function loginWithGoogle() {
  await waitForGoogleScript();

  return new Promise((resolve, reject) => {
    try {
      const client = window.google.accounts.oauth2.initTokenClient({
        client_id: GOOGLE_CLIENT_ID,
        scope: 'openid email profile',
        callback: async (tokenResponse) => {
          if (tokenResponse.error) {
            console.error('Google OAuth token error:', tokenResponse);
            if (tokenResponse.error === 'access_denied') {
              return reject(new Error('Anda membatalkan pilihan akun Google.'));
            }
            return reject(new Error(tokenResponse.error_description || tokenResponse.error || 'Gagal autentikasi Google.'));
          }

          try {
            // Ambil data profil asli langsung dari server Google
            const userInfoRes = await fetch('https://www.googleapis.com/oauth2/v3/userinfo', {
              headers: {
                Authorization: `Bearer ${tokenResponse.access_token}`,
              },
            });

            if (!userInfoRes.ok) {
              throw new Error('Gagal mengambil informasi profil dari server Google.');
            }

            const profile = await userInfoRes.json();

            // Daftarkan/Masuk ke database backend VocalSense
            const authResult = await api.googleLogin(
              tokenResponse.access_token,
              profile.email,
              profile.name || profile.given_name || 'Pengguna Google'
            );

            window.dispatchEvent(new Event('auth-change'));
            window.dispatchEvent(new Event('storage'));

            resolve(authResult.user || profile);
          } catch (err) {
            console.error('Backend Google login synchronization error:', err);
            reject(err);
          }
        },
        error_callback: (error) => {
          console.error('Google OAuth client initialization error:', error);
          if (error.type === 'popup_closed') {
            return reject(new Error('Jendela login Google ditutup sebelum selesai.'));
          }
          if (error.message && error.message.includes('origin')) {
            return reject(new Error('Origin http://localhost:5173 belum didaftarkan di Authorized JavaScript origins pada Google Cloud Console.'));
          }
          reject(new Error(error.message || 'Gagal membuka jendela Google Sign-In.'));
        },
      });

      // Buka popup resmi Google accounts.google.com
      client.requestAccessToken({ prompt: 'select_account' });
    } catch (err) {
      console.error('Fatal Google OAuth client error:', err);
      reject(err);
    }
  });
}
