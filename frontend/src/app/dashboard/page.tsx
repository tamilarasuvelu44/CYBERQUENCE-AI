import Dashboard from "../../screens/Dashboard";
import { ProtectedPage } from "../protected-page";

export default function DashboardPage() {
  return <ProtectedPage><Dashboard /></ProtectedPage>;
}
