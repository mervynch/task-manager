from django.contrib import admin
from .models import User, Project, Task, Comment, ActivityLog
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

# -------------------- USER --------------------
@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Roles', {'fields': ('is_manager',)}),
    )
    list_display = ['username', 'email', 'is_manager', 'is_staff', 'is_superuser']

# -------------------- OTHER MODELS --------------------
@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_by', 'created_at']
    search_fields = ['name', 'created_by__username']

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'creator', 'status', 'updated_at']
    search_fields = ['title', 'creator__username']
    list_filter = ['status']

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['author', 'task', 'created_at']
    search_fields = ['author__username', 'task__title']

@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ['actor', 'verb', 'task', 'extra', 'created_at']
    search_fields = ['actor__username', 'verb', 'task__title']
