import Settings from "../../screens/Settings";
import { ProtectedPage } from "../protected-page";

export default function SettingsPage() {
  return <ProtectedPage><Settings /></ProtectedPage>;
}
