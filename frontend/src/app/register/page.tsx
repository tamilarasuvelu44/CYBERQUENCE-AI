import AuthPage from "../../screens/AuthPage";
import { Providers } from "../providers";

export default function RegisterPage() {
  return <Providers><AuthPage mode="register" /></Providers>;
}
