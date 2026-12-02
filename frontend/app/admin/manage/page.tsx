import type { Metadata } from "next"
import PageHeader from "../_components/PageHeader"
import Categories from "./Categories"
import EventHandoff from "./EventHandoff"

export const metadata: Metadata = { title: "Kategorie wydarzeń" }

/** `ManagePage` — `/admin/manage` (event categories, Module 4). */
export default function ManagePage() {
	return (
		<>
			<PageHeader title="Kategorie wydarzeń" />
			<Categories />
			<EventHandoff />
		</>
	)
}
