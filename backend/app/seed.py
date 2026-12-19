from .database import SessionLocal, Base, engine
from .models import Question

QUESTIONS = {
 "HR / General": [
  ("Tell me about yourself.", "easy", "background,skills,education,project,goal"),
  ("Why should we hire you?", "easy", "skills,learn,team,value,project"),
  ("What are your strengths and weaknesses?", "easy", "strength,weakness,improve,example"),
  ("Describe a challenge you faced in a project and how you solved it.", "medium", "problem,solution,team,result,learned"),
  ("Where do you see yourself in five years?", "easy", "grow,learn,role,company,skills"),
  ("How do you handle tight deadlines?", "medium", "prioritize,plan,communicate,focus,time"),
  ("Why do you want to work in IT?", "easy", "interest,technology,problem,learn,career"),
  ("Tell me about a time you worked in a team.", "medium", "team,role,communication,result,conflict"),
 ],
 "Python Developer": [
  ("What is the difference between a list and a tuple in Python?", "easy", "mutable,immutable,list,tuple,performance"),
  ("Explain how Python manages memory.", "medium", "garbage,reference,counting,heap,memory"),
  ("What are decorators in Python and why are they useful?", "medium", "function,wrapper,decorator,reuse,syntax"),
  ("What is the difference between a shallow copy and a deep copy?", "medium", "shallow,deep,copy,nested,reference"),
  ("Explain list comprehension with an example.", "easy", "list,comprehension,loop,expression,concise"),
  ("What is a virtual environment and why do we use it?", "easy", "virtual,environment,dependencies,isolate,pip"),
  ("What are generators in Python?", "medium", "yield,generator,lazy,memory,iterator"),
 ],
 "SQL / Database": [
  ("What is the difference between INNER JOIN and LEFT JOIN?", "easy", "inner,left,join,matching,null"),
  ("Explain primary key and foreign key.", "easy", "primary,foreign,unique,relationship,table"),
  ("What is normalization and why is it important?", "medium", "normalization,redundancy,table,anomaly,form"),
  ("What is the difference between WHERE and HAVING?", "easy", "where,having,group,aggregate,filter"),
  ("What is an index and how does it improve performance?", "medium", "index,search,fast,query,tradeoff"),
  ("Explain ACID properties of a transaction.", "hard", "atomicity,consistency,isolation,durability,transaction"),
 ],
 "React Developer": [
  ("What is the virtual DOM in React?", "easy", "virtual,dom,diff,render,performance"),
  ("Explain the difference between props and state.", "easy", "props,state,immutable,component,change"),
  ("What are React hooks? Name a few you have used.", "medium", "hooks,usestate,useeffect,function,component"),
  ("What is the purpose of useEffect?", "medium", "effect,side,dependency,lifecycle,fetch"),
  ("Why do we use keys when rendering lists?", "medium", "key,list,unique,identify,render"),
  ("How do you fetch data from an API in React?", "easy", "fetch,axios,useeffect,state,async"),
 ],
}


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Question).count() > 0:
            print("Questions already seeded.")
            return
        for role, items in QUESTIONS.items():
            for text, diff, kw in items:
                db.add(Question(role=role, text=text, difficulty=diff, keywords=kw))
        db.commit()
        print("Seeded", db.query(Question).count(), "questions.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
