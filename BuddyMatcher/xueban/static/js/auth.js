
const Auth = {
    
    isLoggedIn() {
        return localStorage.getItem('isLoggedIn') === 'true';
    },
    
    
    getUserInfo() {
        const userInfo = localStorage.getItem('userInfo');
        return userInfo ? JSON.parse(userInfo) : null;
    },
    
    
    saveUserInfo(userInfo) {
        localStorage.setItem('userInfo', JSON.stringify(userInfo));
        localStorage.setItem('isLoggedIn', 'true');
    },
    
    
    clearUserInfo() {
        localStorage.removeItem('userInfo');
        localStorage.removeItem('isLoggedIn');
    },
    
    
    async login(phone, password) {
        try {
            const response = await fetch('/api/login/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCSRFToken()
                },
                body: JSON.stringify({ phone, password })
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.saveUserInfo(data.user);
                return { success: true, user: data.user };
            } else {
                return { success: false, message: data.message || '登录失败' };
            }
        } catch (error) {
            console.error('登录失败:', error);
            return { success: false, message: '网络错误，请稍后重试' };
        }
    },
    
    
    async register(registrationData) {
        try {
            const response = await fetch('/api/register/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCSRFToken()
                },
                body: JSON.stringify(registrationData)
            });
            
            const data = await response.json();
            
            if (data.success) {
                return { success: true, user: data.user };
            } else {
                return { success: false, message: data.message || '注册失败' };
            }
        } catch (error) {
            console.error('注册失败:', error);
            return { success: false, message: '网络错误，请稍后重试' };
        }
    },
    
    
    async getUserInfoFromServer() {
        try {
            const response = await fetch('/api/user/info/');
            const data = await response.json();
            
            if (data.success) {
                this.saveUserInfo(data.user);
                return { success: true, user: data.user };
            } else {
                this.clearUserInfo();
                return { success: false, message: data.message || '获取用户信息失败' };
            }
        } catch (error) {
            console.error('获取用户信息失败:', error);
            this.clearUserInfo();
            return { success: false, message: '网络错误，请稍后重试' };
        }
    },
    
    
    async logout() {
        try {
            const response = await fetch('/api/logout/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCSRFToken()
                }
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.clearUserInfo();
                return { success: true };
            } else {
                return { success: false, message: data.message || '退出失败' };
            }
        } catch (error) {
            console.error('退出失败:', error);
            this.clearUserInfo();
            return { success: false, message: '网络错误，请稍后重试' };
        }
    },
    
    
    getCSRFToken() {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, 10) === 'csrftoken=') {
                    cookieValue = decodeURIComponent(cookie.substring(10));
                    break;
                }
            }
        }
        return cookieValue;
    },
    
    
    isValidPhone(phone) {
        return /^1[3-9]\d{9}$/.test(phone);
    },
    
    
    isValidPassword(password) {
        return password.length >= 6;
    }
};


if (typeof module !== 'undefined' && module.exports) {
    module.exports = Auth;
}
