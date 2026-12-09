# Disney Family Compound Search

A GitHub Pages site that automatically checks active sale listings near Walt Disney World every night.

## Search goal

- $1,000,000 maximum
- At least 1 acre
- Roughly within a 60-minute drive of Walt Disney World
- Main home target: 3+ bedrooms, 2+ bathrooms, office/den
- Secondary dwelling target: 2+ bedrooms, 2+ bathrooms
- Guest house, pool house, in-law house, detached ADU, or separate residence all count

## Important limitation

The RentCast sale-listing feed reliably provides price, status, beds, baths, lot size, listing dates and location, but it does not always provide the listing remarks needed to prove that a property has a separate 2/2 guest house.

For that reason, the automated search intentionally collects strong candidates with:
- 1+ acre
- <= $1M
- 5+ total bedrooms
- 4+ total bathrooms
- Single Family or Multi-Family
- within a 50-mile radius of Disney

The website labels these as "Needs guest-house verification" until you verify the second residence.

## Setup

1. Create a RentCast account and API key.
2. In GitHub, open this repository.
3. Go to Settings → Secrets and variables → Actions.
4. Click New repository secret.
5. Name it exactly: RENTCAST_API_KEY
6. Paste your RentCast API key as the value.
7. Go to Actions → Nightly Home Search → Run workflow.
8. After it finishes, open `data/homes.json` and confirm homes were added.
9. Go to Settings → Pages.
10. Under Build and deployment, select:
    - Source: Deploy from a branch
    - Branch: main
    - Folder: /(root)
11. Save.

The site will then publish through GitHub Pages.

## Manual verification

When you confirm a property really has a qualifying secondary residence, edit its record in `data/homes.json`:

```json
"secondaryDwellingVerified": true,
"manualNote": "Detached 2 bed / 2 bath guest house with full kitchen."
```

The nightly script preserves these two fields for properties it has already seen.

## Schedule

The workflow runs daily at 07:15 UTC. GitHub Actions uses UTC and scheduled jobs can occasionally run a little later during periods of heavy load.

## Data source

RentCast API:
https://developers.rentcast.io/reference/sale-listings
