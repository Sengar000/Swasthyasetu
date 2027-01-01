import { useContext } from "react";
import { AuthContext } from "../context/authContext";

export default function useAuth() {
    const auth = useContext(AuthContext);
    if (!auth) throw new Error("AuthProvider is missing.");
    return auth;
}