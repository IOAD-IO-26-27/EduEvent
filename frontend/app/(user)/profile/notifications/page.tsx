import { NotificationsView } from "@/components/NotificationsView";
// M2 §6 — miejsce osadzenia widoku NotificationsView / INotifWidget z M7.
export default function Notifications() {
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">twoje konto</span>
        <h1>Powiadomienia</h1>
      </div>
      <NotificationsView />
    </>
  );
}
