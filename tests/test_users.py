import pytest
from uuid import UUID


@pytest.mark.asyncio
class TestUsersAPI:
    """Тесты для эндпоинтов пользователей"""

    async def test_create_user_success(self, client, sample_user_data):
        """Тест успешного создания пользователя"""
        response = await client.post("/users/", json=sample_user_data)
        assert response.status_code == 201
        data = response.json()
        
        assert "id" in data
        assert UUID(data["id"])  # проверка, что это валидный UUID
        assert data["login"] == sample_user_data["login"]
        assert data["project_id"] == sample_user_data["project_id"]
        assert data["env"] == sample_user_data["env"]
        assert data["domain"] == sample_user_data["domain"]
        assert data["locktime"] is None
        assert "password" not in data  # пароль не возвращается

    async def test_create_user_duplicate_login(self, client, sample_user_data, created_user):
        """Тест создания пользователя с уже существующим логином"""
        response = await client.post("/users/", json=sample_user_data)
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    async def test_create_user_invalid_env(self, client, sample_user_data):
        """Тест валидации поля env"""
        invalid_data = sample_user_data.copy()
        invalid_data["env"] = "invalid"
        response = await client.post("/users/", json=invalid_data)
        assert response.status_code == 422  # Validation error

    async def test_create_user_invalid_domain(self, client, sample_user_data):
        """Тест валидации поля domain"""
        invalid_data = sample_user_data.copy()
        invalid_data["domain"] = "invalid"
        response = await client.post("/users/", json=invalid_data)
        assert response.status_code == 422

    async def test_get_users_empty(self, client):
        """Тест получения списка пользователей (пустой)"""
        response = await client.get("/users/")
        assert response.status_code == 200
        assert response.json() == []

    async def test_get_users_with_data(self, client, created_user):
        """Тест получения списка пользователей (с данными)"""
        response = await client.get("/users/")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == created_user["id"]

    async def test_lock_user_success(self, client, created_user):
        """Тест успешной блокировки пользователя"""
        response = await client.post("/users/lock")
        assert response.status_code == 200
        data = response.json()
        
        assert data["id"] == created_user["id"]
        assert data["locktime"] is not None

    async def test_lock_user_already_locked(self, client, created_user):
        """Тест блокировки уже заблокированного пользователя"""
        # Первая блокировка
        await client.post("/users/lock")
        
        # Пытаемся заблокировать снова — должен вернуть того же пользователя
        # По ТЗ: если пользователь уже заблокирован, но locktime не истек,
        # он считается занятым, ищем следующего свободного
        response = await client.post("/users/lock")
        assert response.status_code == 404
        assert "No available user found" in response.json()["detail"]

    async def test_free_users(self, client, created_user):
        """Тест разблокировки всех пользователей"""
        # Сначала блокируем
        await client.post("/users/lock")
        
        # Проверяем, что locktime установлен
        get_response = await client.get("/users/")
        assert get_response.json()[0]["locktime"] is not None
        
        # Разблокируем
        free_response = await client.post("/users/free")
        assert free_response.status_code == 200
        assert free_response.json()["status"] == "ok"
        
        # Проверяем, что locktime сброшен
        get_response = await client.get("/users/")
        assert get_response.json()[0]["locktime"] is None

    async def test_lock_after_free(self, client, created_user):
        """Тест: после разблокировки можно снова заблокировать"""
        await client.post("/users/lock")
        await client.post("/users/free")
        
        response = await client.post("/users/lock")
        assert response.status_code == 200
        assert response.json()["locktime"] is not None

    async def test_lock_multiple_users(self, client, sample_user_data):
        """Тест блокировки с несколькими пользователями"""
        # Создаем двух пользователей
        user1 = await client.post("/users/", json=sample_user_data)
        user2_data = sample_user_data.copy()
        user2_data["login"] = "test2@example.com"
        user2 = await client.post("/users/", json=user2_data)
        
        # Блокируем первого
        lock1 = await client.post("/users/lock")
        assert lock1.json()["id"] == user1.json()["id"]
        
        # Блокируем второго
        lock2 = await client.post("/users/lock")
        assert lock2.json()["id"] == user2.json()["id"]
        
        # Третьего нет
        lock3 = await client.post("/users/lock")
        assert lock3.status_code == 404

    async def test_health_endpoint(self, client):
        """Тест healthcheck"""
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    async def test_root_endpoint(self, client):
        """Тест корневого эндпоинта"""
        response = await client.get("/")
        assert response.status_code == 200
        assert response.json() == {"message": "Botfarm service is running"}