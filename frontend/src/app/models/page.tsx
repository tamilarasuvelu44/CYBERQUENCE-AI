import ModelPerformance from "../../screens/ModelPerformance";
import { ProtectedPage } from "../protected-page";

export default function ModelsPage() {
  return <ProtectedPage><ModelPerformance /></ProtectedPage>;
}
