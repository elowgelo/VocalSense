// IndexedDB Persistent Audio Take Storage for VocalSense AI
const DB_NAME = 'VocalSenseAudioDB';
const STORE_NAME = 'takes';

function openDB() {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === 'undefined') {
      return reject(new Error('IndexedDB not supported'));
    }
    const request = indexedDB.open(DB_NAME, 1);
    request.onupgradeneeded = (e) => {
      const db = e.target.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME);
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

export async function saveAudioTake(id, blob) {
  if (!blob) return;
  try {
    const db = await openDB();
    const tx = db.transaction(STORE_NAME, 'readwrite');
    const store = tx.objectStore(STORE_NAME);
    if (id) {
      store.put(blob, String(id));
    }
    store.put(blob, 'latest');
  } catch (err) {
    console.warn('[VocalSense AudioDB] Save error:', err);
  }
}

export async function getAudioTake(id) {
  try {
    const db = await openDB();
    return new Promise((resolve) => {
      const tx = db.transaction(STORE_NAME, 'readonly');
      const store = tx.objectStore(STORE_NAME);
      const key = id ? String(id) : 'latest';
      const req = store.get(key);
      req.onsuccess = () => resolve(req.result instanceof Blob ? req.result : null);
      req.onerror = () => resolve(null);
    });
  } catch (err) {
    console.warn('[VocalSense AudioDB] Get error:', err);
    return null;
  }
}

export async function deleteAudioTake(id) {
  if (!id) return false;
  try {
    const db = await openDB();
    return new Promise((resolve) => {
      const tx = db.transaction(STORE_NAME, 'readwrite');
      const store = tx.objectStore(STORE_NAME);
      const req = store.delete(String(id));
      req.onsuccess = () => resolve(true);
      req.onerror = () => resolve(false);
    });
  } catch {
    return false;
  }
}

export async function getLocalTakesCount() {
  try {
    const db = await openDB();
    return new Promise((resolve) => {
      const tx = db.transaction(STORE_NAME, 'readonly');
      const store = tx.objectStore(STORE_NAME);
      const req = store.getAllKeys();
      req.onsuccess = () => {
        const keys = Array.isArray(req.result) ? req.result.map(String) : [];
        const nonLatest = keys.filter((k) => k !== 'latest');
        if (nonLatest.length > 0) {
          resolve(nonLatest.length);
        } else if (keys.includes('latest')) {
          resolve(1);
        } else {
          resolve(0);
        }
      };
      req.onerror = () => resolve(0);
    });
  } catch {
    return 0;
  }
}

export async function clearAllAudioTakes() {
  try {
    const db = await openDB();
    return new Promise((resolve) => {
      const tx = db.transaction(STORE_NAME, 'readwrite');
      const store = tx.objectStore(STORE_NAME);
      const req = store.clear();
      req.onsuccess = () => resolve(true);
      req.onerror = () => resolve(false);
    });
  } catch {
    return false;
  }
}
