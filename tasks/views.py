from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth import login
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

from .models import Task, Project, Comment, ActivityLog, User
from .forms import CustomUserCreationForm, TaskForm, ProjectForm, CommentForm


# -------------------- SIGNUP --------------------
class SignupView(CreateView):
    form_class = CustomUserCreationForm
    template_name = 'tasks/signup.html'
    success_url = reverse_lazy('dashboard')

    def form_valid(self, form):
        user = form.save(commit=False)
        user.is_staff = True  # ensures user is visible in admin
        user.save()
        login(self.request, user)  # automatically log in
        return super().form_valid(form)


# -------------------- DASHBOARD --------------------
class DashboardView(LoginRequiredMixin, View):
    def get(self, request):
        user = request.user
        assigned_tasks = Task.objects.filter(assignees=user).order_by('-updated_at')
        created_tasks = Task.objects.filter(creator=user).order_by('-updated_at')
        projects = user.projects.all()
        context = {
            'assigned_tasks': assigned_tasks,
            'created_tasks': created_tasks,
            'projects': projects
        }
        return render(request, 'tasks/dashboard.html', context)


# -------------------- TASK --------------------
class TaskDetailView(LoginRequiredMixin, DetailView):
    model = Task
    template_name = 'tasks/task_details.html'
    context_object_name = 'task'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['comment_form'] = CommentForm()
        return ctx


class TaskCreateView(LoginRequiredMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = 'tasks/task_form.html'
    success_url = reverse_lazy('dashboard')

    def form_valid(self, form):
        task = form.save(commit=False)
        task.creator = self.request.user
        task.save()
        form.save_m2m()
        ActivityLog.objects.create(actor=self.request.user, verb='created task', task=task)
        messages.success(self.request, 'Task created successfully.')
        return super().form_valid(form)


class TaskUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = 'tasks/task_form.html'
    success_url = reverse_lazy('dashboard')

    def test_func(self):
        t = self.get_object()
        return self.request.user == t.creator or self.request.user.is_manager or self.request.user.is_superuser

    def form_valid(self, form):
        task = form.save(commit=False)
        task.creator = self.request.user
        task.save()
        form.save_m2m()
        ActivityLog.objects.create(actor=self.request.user, verb='updated task', task=task)
        messages.success(self.request, 'Task updated successfully.')
        return super().form_valid(form)


class TaskDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Task
    template_name = 'tasks/task_confirm_delete.html'
    success_url = reverse_lazy('dashboard')

    def test_func(self):
        t = self.get_object()
        return self.request.user == t.creator or self.request.user.is_manager or self.request.user.is_superuser

    def delete(self, request, *args, **kwargs):
        t = self.get_object()
        ActivityLog.objects.create(actor=self.request.user, verb='deleted task', extra=t.title)
        messages.success(self.request, 'Task deleted successfully.')
        return super().delete(request, *args, **kwargs)


@login_required
def add_comment(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.task = task
            comment.author = request.user
            comment.save()
            ActivityLog.objects.create(actor=request.user, verb='commented', task=task)
            messages.success(request, 'Comment added successfully.')
    return redirect('task_detail', pk=pk)


# -------------------- PROJECT --------------------
class ProjectCreateView(LoginRequiredMixin, View):
    def get(self, request):
        form = ProjectForm()
        return render(request, 'tasks/project_form.html', {'form': form})

    def post(self, request):
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.created_by = request.user
            project.save()
            form.save_m2m()
            ActivityLog.objects.create(actor=request.user, verb='created project', extra=project.name)
            messages.success(request, 'Project created successfully.')
            return redirect('dashboard')
        return render(request, 'tasks/project_form.html', {'form': form})


# -------------------- ACTIVITY --------------------
class ActivityListView(LoginRequiredMixin, ListView):
    model = ActivityLog
    template_name = 'tasks/activity_list.html'
    context_object_name = 'activities'
    paginate_by = 30

    def get_queryset(self):
        user = self.request.user
        if user.is_manager or user.is_superuser:
            return ActivityLog.objects.order_by('-created_at')
        return ActivityLog.objects.filter(
            Q(actor=user) |
            Q(task__assignees=user) |
            Q(task__project__members=user)
        ).order_by('-created_at')
