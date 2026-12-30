from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict, Field, field_validator
class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: str
    @field_validator("full_name")
    @classmethod
    def validate_name(cls, value):
        value = value.strip()
        if not value or len(value) > 120: raise ValueError("Full name must be 1-120 characters")
        return value
    @field_validator("password")
    @classmethod
    def validate_password(cls, value):
        if len(value) < 8: raise ValueError("Password must contain at least 8 characters")
        if len(value.encode("utf-8")) > 72: raise ValueError("Password must be at most 72 UTF-8 bytes")
        return value
class UserOut(BaseModel): id:int; email:EmailStr; full_name:str; is_online:bool=False; model_config=ConfigDict(from_attributes=True)
class Token(BaseModel): access_token:str; token_type:str="bearer"
class ChatCreate(BaseModel): name:str; member_ids:list[int]=Field(default_factory=list); is_group:bool=False
class MessageCreate(BaseModel): content:str
class MessageOut(BaseModel): id:int; chat_id:int; sender_id:int; content:str; created_at:datetime; is_opportunity:bool; model_config=ConfigDict(from_attributes=True)
class ReminderCreate(BaseModel):
    remind_at:datetime
    repeat_minutes:int=Field(default=1440, ge=5, le=10080)
class InterestUpdate(BaseModel): interests:list[str]=Field(default_factory=list); preferred_categories:list[str]=Field(default_factory=list)

class NotificationPreferencesUpdate(BaseModel):
    opportunity_alerts: bool = True
    deadline_reminders: bool = True
    daily_digest: bool = False
    quiet_hours_enabled: bool = False
    quiet_hours_start: str = "22:00"
    quiet_hours_end: str = "08:00"

    @field_validator("quiet_hours_start", "quiet_hours_end")
    @classmethod
    def validate_time(cls, value):
        from datetime import datetime
        try:
            datetime.strptime(value, "%H:%M")
        except ValueError:
            raise ValueError("Time must be in HH:MM format")
        return value
