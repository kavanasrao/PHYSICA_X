import { notFound } from "next/navigation";
import { laboratories } from "../../observatory/laboratories";
import { Workbench } from "../../lab/workbench";
import Experiment from "../experiment";
import { models } from "../models";

export function generateStaticParams() {
  return laboratories.map(item => ({lab:item.name.toLowerCase()}));
}
export default async function Laboratory({params}: {params:Promise<{lab:string}>}) {
  const {lab} = await params;
  if (lab === "crystal" || lab === "metrology") return <Workbench mode={lab}/>;
  if (!Object.hasOwn(models,lab)) notFound();
  return <Experiment lab={lab as keyof typeof models}/>;
}

