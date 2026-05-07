#!/bin/bash
dev_env="172.16.1.7 172.16.1.8"
test_env="172.16.1.9 172.16.1.10"
beta_env="172.16.1.11 172.16.1.12"

git_version='1.5'
history_path='/opt'
code_dir='/project/aiops-backend'
project_name='aiops-backend'
pkg_name="${project_name}-${git_version}.tar.gz"
pkg_dir="${project_name}-${git_version}"
venv_path="${code_dir}/venv"
service_name='aiops-backend'

cd /opt/aiops/backend
# 打包后端代码（排除 venv、__pycache__、.pyc）
mkdir -p ${pkg_dir}
rsync -a --exclude='venv' --exclude='__pycache__' --exclude='*.pyc' --exclude='.git' ./ ${pkg_dir}/
tar zcf ${pkg_name} ${pkg_dir}

## 部署到目标机器
for ip in ${dev_env};do
  scp ${pkg_name} root@${ip}:${history_path}
  ssh root@${ip} "tar xf ${history_path}/${pkg_name} -C ${history_path}"
  ssh root@${ip} "rm -f ${code_dir} && ln -s ${history_path}/${pkg_dir} ${code_dir}"
  # 安装依赖
  ssh root@${ip} "cd ${code_dir} && python3 -m venv ${venv_path} && ${venv_path}/bin/pip install -r requirements.txt -q"
  # 执行迁移
  ssh root@${ip} "cd ${code_dir} && ${venv_path}/bin/python manage.py migrate --noinput"
  # 重启服务
  ssh root@${ip} "systemctl restart ${service_name} || echo '请手动重启后端服务'"
done

cd /opt/aiops/backend
rm -fr ${pkg_name} ${pkg_dir}
