import { defineStore } from "pinia";
import { computed, ref } from 'vue';
import axios from 'axios';
import Cookies from "js-cookie";
import useCartStore from './cartStore';

const useProfileStore = defineStore('profileStore', () => {

    const isAuthenticated = ref(false);
    const userName = ref(null);
    const isSuperuser = ref(false);
    const role = ref(null);
    const loaded = ref(false);
    const homePage = computed(() => {
        if (isSuperuser.value) return '/orders';
        return role.value === 'courier' ? '/deliveries' : '/products';
    });
    
    async function fetchMe() {
        const r = await axios.get("/api/profile/me/");
        axios.defaults.headers.common['X-CSRFToken'] = Cookies.get("csrftoken");
        isAuthenticated.value = r.data.is_authenticated;
        const username = r.data.is_authenticated ? r.data.username : null;
        if (userName.value !== username) useCartStore().clear();
        userName.value = username;
        isSuperuser.value = r.data.is_authenticated ? r.data.is_superuser : false;
        if (!isAuthenticated.value) role.value = null;
        else if (isSuperuser.value) role.value = 'admin';
        else role.value = r.data.role === 2 ? 'courier' : 'client';
        if (role.value === 'client') await useCartStore().loadCart();
        loaded.value = true;
    }

    async function login(username, password) {
        await axios.post('/api/profile/login/', {
            username: username,
            password: password,
        })
        await fetchMe();
    }

    async function logout() {
        await axios.post("/api/profile/logout/")
        await fetchMe();
    }

    async function register(username, password) {
        await axios.post('/api/profile/register/', { username, password });
        await fetchMe();
    }

    return {
        isAuthenticated,
        userName,
        isSuperuser,
        role,
        loaded,
        homePage,

        fetchMe,
        login,
        register,
        logout,
    }
})

export default useProfileStore;
