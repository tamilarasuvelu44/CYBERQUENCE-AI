import Admin from "../../screens/Admin";
import { ProtectedPage } from "../protected-page";

export default function AdminPage() {
  return <ProtectedPage><Admin /></ProtectedPage>;
}
