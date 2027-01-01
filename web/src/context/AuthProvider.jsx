import { useState } from "react";
import { AuthContext } from "./authContext";
import * as service from "../services/authService";

function activeMembership(item) {
    const today = new Date().toISOString().slice(0, 10);
    return item.is_active === true &&
        (!item.valid_from || item.valid_from <= today) &&
        (!item.valid_until || item.valid_until >= today);
}

export default function AuthProvider({ children }) {
    const [user, setUser] = useState(null);
    const [choices, setChoices] = useState([]);
    const [scope, setScope] = useState(null);

    async function signIn(credentials) {
        const { csrf_token } = await service.getCsrf();
        await service.login(credentials, csrf_token);
        try {
            const me = await service.getMe();
            const facilities = await service.getFacilities();
            // The membership directory is not needed to select one's own membership.
            const allowed = me.memberships.filter(activeMembership).flatMap(membership => {
                const facility = facilities.results.find(item =>
                    item.id === membership.facility_id && item.is_active === true);
                return facility ? [{ membership, facility }] : [];
            });
            setScope(null);
            setChoices(allowed);
            setUser(me.user);
        } catch (error) {
            await service.logout();
            throw error;
        }
    }

    function selectScope(membershipId) {
        const choice = choices.find(item => item.membership.id === membershipId);
        if (!choice || !activeMembership(choice.membership)) {
            throw new Error("Select an authorized membership.");
        }
        service.selectMockScope(choice.facility.id, choice.membership.id);
        setScope(choice);
    }

    async function signOut() {
        try {
            await service.logout();
        } finally {
            setScope(null);
            setChoices([]);
            setUser(null);
        }
    }

    function can(capability) {
        return Boolean(scope && activeMembership(scope.membership) &&
            scope.membership.capabilities?.includes(capability));
    }

    return (
        <AuthContext.Provider value={{ user, choices, scope, signIn, signOut, selectScope, can }}>
            {children}
        </AuthContext.Provider>
    );
}