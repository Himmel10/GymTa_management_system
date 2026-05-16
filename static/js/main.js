/* ─────────────────────────────────────────────
   IRONTRACK — MAIN JS
───────────────────────────────────────────── */

// ── CLOCK ──
function updateClock() {
    const now = new Date();
    const timeEl = document.getElementById('sidebarTime');
    const dateEl = document.getElementById('topBarDate');
    if (timeEl) {
        timeEl.textContent = now.toLocaleTimeString('en-PH', { hour: '2-digit', minute: '2-digit' });
    }
    if (dateEl) {
        dateEl.textContent = now.toLocaleDateString('en-PH', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
    }
}
updateClock();
setInterval(updateClock, 1000);

// ── TOAST ──
const toastContainer = (() => {
    const el = document.createElement('div');
    el.className = 'toast-container';
    document.body.appendChild(el);
    return el;
})();

function showToast(message, type = 'info') {
    const icons = { success: 'fa-circle-check', error: 'fa-circle-xmark', info: 'fa-circle-info' };
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `<i class="fa-solid ${icons[type]} ${type}"></i><span>${message}</span>`;
    toastContainer.appendChild(toast);
    setTimeout(() => { toast.style.opacity = '0'; toast.style.transform = 'translateX(20px)'; toast.style.transition = '.3s'; setTimeout(() => toast.remove(), 300); }, 3200);
}

// ── MODAL ──
const backdrop = document.getElementById('modalBackdrop');

function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    modal.classList.add('active');
    backdrop.classList.add('active');
    document.body.style.overflow = 'hidden';
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    modal.classList.remove('active');
    backdrop.classList.remove('active');
    document.body.style.overflow = '';
}

function closeAllModals() {
    document.querySelectorAll('.modal.active').forEach(m => m.classList.remove('active'));
    backdrop.classList.remove('active');
    document.body.style.overflow = '';
}

backdrop.addEventListener('click', closeAllModals);

document.addEventListener('keydown', e => {
    if (e.key === 'Escape') closeAllModals();
});

// ── PHOTO URL PREVIEW ──
function bindPhotoPreview(inputId, previewId) {
    const input = document.getElementById(inputId);
    const preview = document.getElementById(previewId);
    if (!input || !preview) return;
    input.addEventListener('input', () => {
        const url = input.value.trim();
        if (url) {
            preview.src = url;
            preview.onerror = () => { preview.src = ''; };
        } else {
            preview.src = '';
        }
    });
}

// ── API HELPERS ──
async function apiGet(url) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(await res.text());
    return res.json();
}

async function apiPost(url, data) {
    const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || 'Request failed');
    return json;
}

async function apiPut(url, data = {}) {
    const res = await fetch(url, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || 'Request failed');
    return json;
}

async function apiDelete(url) {
    const res = await fetch(url, { method: 'DELETE' });
    if (!res.ok) throw new Error(await res.text());
    return res.json();
}

// ── FORMAT HELPERS ──
function formatDateTime(iso) {
    if (!iso) return '—';
    return new Date(iso).toLocaleString('en-PH', { month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit' });
}

function formatDate(iso) {
    if (!iso) return '—';
    return new Date(iso + 'T00:00:00').toLocaleDateString('en-PH', { month: 'short', day: 'numeric', year: 'numeric' });
}

function formatCurrency(amount) {
    return '₱' + Number(amount).toLocaleString('en-PH');
}

function avatarHTML(photoUrl, name, size = 'sm') {
    const cls = size === 'lg' ? 'profile-avatar' : 'avatar';
    const phCls = size === 'lg' ? 'profile-avatar-placeholder' : 'avatar-placeholder';
    if (photoUrl) {
        return `<img class="${cls} zoomable-image" src="${photoUrl}" alt="${name}" onclick="this.src && openImageZoom(this.src)" onerror="this.style.display='none';this.nextSibling.style.display='grid'">
                <div class="${phCls}" style="display:none"><i class="fa-solid fa-user"></i></div>`;
    }
    return `<div class="${phCls}"><i class="fa-solid fa-user"></i></div>`;
}

// ── IMAGE ZOOM ──
function openImageZoom(imageSrc) {
    const modal = document.getElementById('imageZoomModal');
    const img = document.getElementById('zoomedImage');
    if (modal && img) {
        img.src = imageSrc;
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    }
}

function closeImageZoom() {
    const modal = document.getElementById('imageZoomModal');
    if (modal) {
        modal.classList.remove('active');
        document.body.style.overflow = '';
    }
}

// Close zoom on backdrop click
document.addEventListener('DOMContentLoaded', () => {
    const imageZoomModal = document.getElementById('imageZoomModal');
    if (imageZoomModal) {
        imageZoomModal.addEventListener('click', (e) => {
            if (e.target === imageZoomModal) {
                closeImageZoom();
            }
        });
        // Close on Escape key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && imageZoomModal.classList.contains('active')) {
                closeImageZoom();
            }
        });
    }
});

function badgeHTML(text, extraClass = '') {
    const cls = extraClass || `badge-${text.toLowerCase()}`;
    return `<span class="badge ${cls}">${text}</span>`;
}

function emptyStateHTML(icon, message) {
    return `<div class="empty-state"><i class="fa-solid ${icon}"></i><p>${message}</p></div>`;
}

// ── SEARCH FILTER ──
function bindSearch(inputId, rowSelector) {
    const input = document.getElementById(inputId);
    if (!input) return;
    input.addEventListener('input', () => {
        const q = input.value.toLowerCase();
        document.querySelectorAll(rowSelector).forEach(row => {
            row.style.display = row.textContent.toLowerCase().includes(q) ? '' : 'none';
        });
    });
}
