import { PrismaClient } from "@prisma/client";
const prisma = new PrismaClient();

export default async function Page() {
  const posts = await prisma.post.findMany();
  return <ul>{posts.map((p) => <li key={p.id}>{p.title}</li>)}</ul>;
}
