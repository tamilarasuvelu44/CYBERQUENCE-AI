import Identity from "../../screens/Identity";
import { ProtectedPage } from "../protected-page";

export default function IdentityPage() {
  return <ProtectedPage><Identity /></ProtectedPage>;
}
