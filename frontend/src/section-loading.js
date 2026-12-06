import { warmRead } from './api.js';

// Only the section the person points to or focuses is anticipated. No bulk
// fetching, polling, action endpoints, storage access, or permission snapshots.
export function sectionReadPath(tab, portal) {
  return {
    'staff-overview': `workspace-summary/?portal=${portal}`,
    overview: 'volunteer-overview/',
    matching: 'activities/operations/events/?compact=1&page=1',
    participants: 'activities/operations/events/?compact=1&page=1',
    documents: 'documents/',
    'document-review': 'documents/review-queue/?page=1',
    notifications: 'activities/notifications/?page=1&unread_only=0',
    availability: 'volunteer/availability/',
    profile: 'profile/',
  }[tab];
}

export function prepareSection(tab, portal) {
  const path = sectionReadPath(tab, portal);
  if (path) void warmRead(path);
}
