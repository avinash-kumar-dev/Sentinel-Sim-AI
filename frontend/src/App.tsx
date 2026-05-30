import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Layout } from "./components/layout/Layout";
import { UploadPage } from "./pages/UploadPage";
import { SimulationPage } from "./pages/SimulationPage";
import { EvalDashboardPage } from "./pages/EvalDashboardPage";
import { ReportPage } from "./pages/ReportPage";

function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<UploadPage />} />
          <Route path="/simulate" element={<SimulationPage />} />
          <Route path="/eval" element={<EvalDashboardPage />} />
          <Route path="/report" element={<ReportPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}

export default App;
