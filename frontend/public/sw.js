// M2 — Service Worker odbiera powiadomienia Web Push i otwiera EduEvent po kliknięciu.
self.addEventListener("push", (event) => {
  const payload = event.data ? event.data.json() : {};
  event.waitUntil(
    self.registration.showNotification(payload.title || "EduEvent", {
      body: payload.body || payload.description || "Masz nowe powiadomienie.",
      data: { url: payload.url || "/profile/notifications" },
      icon: "/icon-192.png",
    }),
  );
});
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(
    clients.openWindow(
      event.notification.data?.url || "/profile/notifications",
    ),
  );
});
