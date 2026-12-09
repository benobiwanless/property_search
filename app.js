const $ = s => document.querySelector(s);
let allHomes = [];

function money(v) {
  return new Intl.NumberFormat('en-US', {style:'currency', currency:'USD', maximumFractionDigits:0}).format(v || 0);
}
function fmtDate(s) {
  if (!s) return '—';
  return new Date(s).toLocaleDateString('en-US', {month:'short', day:'numeric', year:'numeric'});
}
function isNew(h) {
  if (!h.listedDate) return false;
  return (Date.now() - new Date(h.listedDate).getTime()) <= 7*86400000;
}
function acreage(h) {
  return h.acres ?? ((h.lotSize || 0) / 43560);
}
function googleMapsLink(h) {
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(h.formattedAddress || '')}`;
}
function listingSearchLink(h) {
  return `https://www.google.com/search?q=${encodeURIComponent((h.formattedAddress || '') + ' home for sale')}`;
}

function render() {
  const q = $('#search').value.trim().toLowerCase();
  const filter = $('#statusFilter').value;
  const sort = $('#sort').value;

  let homes = allHomes.filter(h => {
    const text = JSON.stringify(h).toLowerCase();
    if (q && !text.includes(q)) return false;
    if (filter === 'verified' && !h.secondaryDwellingVerified) return false;
    if (filter === 'review' && h.secondaryDwellingVerified) return false;
    if (filter === 'new' && !isNew(h)) return false;
    return true;
  });

  homes.sort((a,b) => {
    if (sort === 'priceLow') return (a.price||0) - (b.price||0);
    if (sort === 'priceHigh') return (b.price||0) - (a.price||0);
    if (sort === 'acreage') return acreage(b) - acreage(a);
    if (sort === 'distance') return (a.distanceToDisneyMiles??999) - (b.distanceToDisneyMiles??999);
    return new Date(b.listedDate||0) - new Date(a.listedDate||0);
  });

  $('#homes').innerHTML = homes.map(h => `
    <article class="card">
      <div class="card-body">
        <div class="badges">
          ${isNew(h) ? '<span class="badge new">NEW</span>' : ''}
          ${h.secondaryDwellingVerified
            ? '<span class="badge verified">Guest house verified</span>'
            : '<span class="badge review">Needs guest-house verification</span>'}
          <span class="badge">${h.propertyType || 'Residential'}</span>
        </div>
        <h2 class="address">${h.formattedAddress || 'Address unavailable'}</h2>
        <div class="price">${money(h.price)}</div>

        <div class="meta">
          <div><strong>${(h.bedrooms ?? '—')}</strong><span>Total beds</span></div>
          <div><strong>${(h.bathrooms ?? '—')}</strong><span>Total baths</span></div>
          <div><strong>${acreage(h).toFixed(2)}</strong><span>Acres</span></div>
          <div><strong>${h.distanceToDisneyMiles?.toFixed?.(1) ?? '—'}</strong><span>Miles to Disney*</span></div>
        </div>

        <div class="note">
          <strong>Listed:</strong> ${fmtDate(h.listedDate)} ·
          <strong>Days on market:</strong> ${h.daysOnMarket ?? '—'}<br>
          ${h.matchReason || 'Large-acreage multi-generational candidate.'}
        </div>

        <div class="actions">
          <a class="btn primary" target="_blank" rel="noopener" href="${listingSearchLink(h)}">Find Listing</a>
          <a class="btn" target="_blank" rel="noopener" href="${googleMapsLink(h)}">Map</a>
        </div>
      </div>
    </article>
  `).join('');

  $('#empty').hidden = homes.length !== 0;
  $('#count').textContent = allHomes.length;
  $('#newCount').textContent = allHomes.filter(isNew).length;
  $('#verifiedCount').textContent = allHomes.filter(h => h.secondaryDwellingVerified).length;
}

fetch('data/homes.json?ts=' + Date.now())
  .then(r => r.json())
  .then(data => {
    allHomes = data.homes || [];
    $('#lastUpdated').textContent = data.updatedAt ? fmtDate(data.updatedAt) : '—';
    render();
  })
  .catch(() => {
    $('#empty').hidden = false;
    $('#empty').textContent = 'Could not load property data.';
  });

['search','statusFilter','sort'].forEach(id => $('#'+id).addEventListener('input', render));
