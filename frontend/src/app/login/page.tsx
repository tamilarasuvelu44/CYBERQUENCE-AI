import AuthPage from "../../screens/AuthPage";
import { Providers } from "../providers";

export default function LoginPage() {
  return <Providers><AuthPage mode="login" /></Providers>;
}
