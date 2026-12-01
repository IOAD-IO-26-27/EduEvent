import { EventForm } from "@/components/EventForm";
export default function NewEvent() {
  return (
    <>
      <div className="page-intro">
        <span className="eyebrow">DLA ORGANIZATORA</span>
        <h1>Utwórz wydarzenie</h1>
        <p>Możesz zapisać szkic teraz i uzupełnić szczegóły później.</p>
      </div>
      <EventForm />
    </>
  );
}
