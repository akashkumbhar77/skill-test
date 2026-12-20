# Lens: React

- Hooks: dependency arrays complete (no stale closures); no hooks called conditionally; effects clean up subscriptions,
  timers and listeners.
- State: no setState during render; derived values computed, not duplicated into state; list keys stable IDs, not indexes,
  when items can reorder.
- Async UI: loading, empty and error states exist; a request that resolves after unmount or after a newer request
  doesn't overwrite fresh state.
- Forms: double-submit prevented on actions with side effects (payments, sales); server errors shown, not swallowed.
- Security: no `dangerouslySetInnerHTML` with user data; no secrets in client code.
- Accessibility basics on new interactive elements: labels, keyboard reachable, focus not lost after actions.
