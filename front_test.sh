#!/bin/bash
dev_env="172.16.1.7 172.16.1.8"
test_env="172.16.1.9 172.16.1.10"
beta_env="172.16.1.11 172.16.1.12"

git_version='1.5'
history_path='/opt'
code_dir='/project/aiops'
project_name='aiops'
pkg_name="${project_name}-${git_version}.tar.gz"
pkg_dir="${project_name}-${git_version}"

cd /opt/aiops/frontend
. ~/.bashrc
npm install
npm run build
mv dist ${pkg_dir}
tar zcf ${pkg_name} ${pkg_dir}
## 部署到目标机器
for ip in ${dev_env};do
  scp ${pkg_name} root@${ip}:${history_path}
  ssh root@${ip} "tar xf ${history_path}/${pkg_name} -C ${history_path}"
  ssh root@${ip} "rm -f ${code_dir} && ln -s ${history_path}/${pkg_dir} ${code_dir}"
done
cd /opt/aiops/frontend
rm -fr ${pkg_name} ${pkg_dir} node_modules
