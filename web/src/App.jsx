import { BrowserRouter } from "react-router";
import AuthProvider from "./context/AuthProvider";
import AppRoutes from "./routes/AppRoutes";
import "./styles/components.css";
import "./styles/auth.css";

export default function App() {
    return (
        <BrowserRouter>
            <AuthProvider><AppRoutes /></AuthProvider>
        </BrowserRouter>
    );
}